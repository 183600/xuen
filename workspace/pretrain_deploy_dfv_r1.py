#!/usr/bin/env python3
"""DFV-PD (Round 1): Deployment-aware Pretraining + Landing Distillation for DFV.

承接 DFV-SR（可扩展路线图），引入本轮灵感词「预训练」与「应用落地」：
1. PretrainMixer   : 在有限数据供给与部署分布下求解最坏覆盖最优的预训练配比
2. TransferError   : 预训练覆盖率 r -> 有效数据 D_eff -> 下游误差的可辨识代理模型
3. FieldCalibrator : 少量现场样本校准；计算达到落地门槛所需现场样本数
4. DistillSweeper  : 预训练 MoFE 教师 -> 小容量/少 ODE 步学生蒸馏，含边端延迟
5. run_all()       : 预训练配比、落地方案对比、蒸馏扫描、预算分配与消融

运行:
  PYTHONPATH=.pylibs python3 pretrain_deploy_dfv_r1.py
"""
from __future__ import annotations
import math
from typing import Dict, List, Tuple
import numpy as np

try:
    from scipy.optimize import linprog
except Exception:  # pragma: no cover
    linprog = None

SEED = 20261230
TARGETS = ["arm", "dual_arm", "mobile", "soft_hand", "quadruped", "humanoid"]
TARGET_CN = dict(arm="单臂", dual_arm="双臂", mobile="移动底盘",
                 soft_hand="软体手", quadruped="四足", humanoid="人形")
# 部署分布（来自路线图/产学研需求的现场权重）
PI = np.array([0.22, 0.14, 0.14, 0.18, 0.16, 0.16])
# 各目标本征难度（人形与软体最难）
DIFF = np.array([0.030, 0.040, 0.035, 0.055, 0.045, 0.060])

SOURCES = ["lab_arm", "dual_arm_table", "mobile_manip", "soft_tactile",
           "legged_wild", "humanoid_sim", "cross_emb_mix", "sim_generic", "web_generic"]
# C[s,t]：源域 s 对目标形态 t 的可迁移覆盖度（由历史迁移实验/相似度估计）
C = np.array([
    [0.95, 0.72, 0.15, 0.12, 0.05, 0.10],
    [0.70, 0.95, 0.15, 0.18, 0.05, 0.12],
    [0.20, 0.25, 0.95, 0.15, 0.10, 0.15],
    [0.15, 0.20, 0.10, 0.95, 0.05, 0.10],
    [0.05, 0.10, 0.25, 0.05, 0.95, 0.60],
    [0.15, 0.22, 0.15, 0.10, 0.55, 0.92],
    [0.60, 0.62, 0.58, 0.60, 0.56, 0.58],   # 稀缺高质量跨本体语料
    [0.28, 0.28, 0.28, 0.28, 0.28, 0.28],   # 大量廉价仿真数据
    [0.20, 0.20, 0.20, 0.20, 0.20, 0.20],   # 大量互联网/通用视频
])
# 各源可供给量上限（占总预训练预算比例）；稀缺源受限，仿真/网络源充足
CAPS = np.array([0.25, 0.25, 0.25, 0.25, 0.25, 0.25, 0.20, 1.00, 1.00])

D_TOTAL = 8192.0
T_PRE = 1024.0
N_STUDENT = 384.0
H_TEACHER = 10
H_STUDENT = 2
KAPPA_DISTILL = 1.6
ETA_DIRECT = 0.45
EDGE_HW = 1.05
L_EDGE_MS = 12.0
FLOW_STEP_MS = 0.5

# 误差代理参数（可由缩放律探测拟合）
A_CAP, ALPHA = 0.20, 0.30
B_DATA, BETA = 0.22, 0.20
C_GAP = 0.14
D0 = 8.0
Q_FIELD = 8.0
K0_FIELD = 9.0
FIELD_COST = 40.0
S_GATE = 0.82
GATE_MEAN = 0.82
GATE_WORST = 0.80
K_BUDGET = 26


def relevance(p: np.ndarray) -> np.ndarray:
    return p @ C


def solve_mix(lam: float = 0.6, caps: np.ndarray = CAPS) -> Tuple[np.ndarray, np.ndarray]:
    """max_{p,z} lam * pi^T C^T p + (1-lam) z  s.t.  (C^T p)_t >= z, sum p=1, 0<=p<=caps."""
    if linprog is None:
        p = np.ones(len(SOURCES)) / len(SOURCES)
        for it in range(3000):
            r = relevance(p)
            grad = lam * (C @ PI)
            idx = np.where(r <= r.min() + 1e-9)[0]
            grad = grad + (1.0 - lam) * C[:, idx].mean(axis=1)
            w = p * np.exp(2.0 * grad / (1.0 + it / 800.0))
            p = w / max(w.sum(), 1e-12)
        return p, relevance(p)
    n = len(SOURCES)
    c = np.zeros(n + 1)
    c[:n] = -lam * (C @ PI)
    c[-1] = -(1.0 - lam)
    A, b = [], []
    for t in range(len(TARGETS)):
        row = np.zeros(n + 1)
        row[:n] = -C[:, t]
        row[-1] = 1.0
        A.append(row)
        b.append(0.0)
    Aeq = np.zeros((1, n + 1))
    Aeq[0, :n] = 1.0
    bounds = [(0.0, float(caps[i])) for i in range(n)] + [(None, None)]
    res = linprog(c, A_ub=np.array(A), b_ub=np.array(b), A_eq=Aeq,
                  b_eq=np.array([1.0]), bounds=bounds, method="highs")
    if not res.success:
        raise RuntimeError(f"LP failed: {res.message}")
    p = np.clip(res.x[:n], 0.0, None)
    p = p / p.sum()
    return p, relevance(p)


def fill_preference(pref: List[int], caps: np.ndarray = CAPS) -> np.ndarray:
    """按偏好顺序在供给上限内填充预算；若这些源不足，余量均摊到其余源。"""
    n = len(SOURCES)
    p = np.zeros(n)
    for i in pref:
        add = min(caps[i] - p[i], 1.0 - p.sum())
        p[i] += add
    while p.sum() < 1.0 - 1e-12:
        avail = [i for i in range(n) if p[i] < caps[i] - 1e-12]
        if not avail:
            break
        room = 1.0 - p.sum()
        for i in avail:
            p[i] += min(room / len(avail), caps[i] - p[i])
    return p / p.sum()


def make_mixes() -> Dict[str, np.ndarray]:
    deploy, _ = solve_mix(0.6)
    return {
        "scratch": np.zeros(len(SOURCES)),
        "web_generic": fill_preference([8]),
        "sim_generic": fill_preference([7]),
        "lab_only": fill_preference([0, 1, 2, 3]),
        "uniform": fill_preference([]),
        "deploy_aware": deploy,
    }


def base_latency(N: float, M: float, E: float, k: int = 2, rho: float = 0.25) -> float:
    return 7.0 + 0.003 * (N + k * rho * N) + 0.35 * k + 0.1 * E + 0.01 * M


def latency_ms(N: float, M: float, E: float, H: int = 1, edge: bool = True) -> float:
    L = base_latency(N, M, E) + FLOW_STEP_MS * (H - 1)
    return EDGE_HW * L if edge else L


def error_per_target(r: np.ndarray, N: float, D: float, k: int = 0,
                     kappa: float = 1.0, flow_penalty: float = 0.0) -> np.ndarray:
    Deff = kappa * D * r + Q_FIELD * k
    ep = np.array([
        DIFF[t] + A_CAP * N ** (-ALPHA)
        + B_DATA * (Deff[t] + D0) ** (-BETA)
        + C_GAP * (1.0 - r[t]) * math.exp(-k / K0_FIELD)
        + flow_penalty
        for t in range(len(TARGETS))
    ])
    return ep


def success_stats(r: np.ndarray, N: float, D: float, k: int = 0,
                  kappa: float = 1.0, flow_penalty: float = 0.0) -> Tuple[float, float, np.ndarray]:
    s = np.clip(1.0 - error_per_target(r, N, D, k, kappa, flow_penalty), 0.0, 1.0)
    return float(PI @ s), float(s.min()), s


def field_samples_needed(r: np.ndarray, N: float, D: float, kappa: float = 1.0,
                         threshold: float = S_GATE, max_k: int = 300,
                         flow_penalty: float = 0.0) -> List[int]:
    ks = []
    for t in range(len(TARGETS)):
        got = max_k
        for k in range(0, max_k + 1):
            s = float(np.clip(1.0 - error_per_target(r, N, D, k, kappa, flow_penalty)[t], 0.0, 1.0))
            if s >= threshold:
                got = k
                break
        ks.append(got)
    return ks


def success_with_ks(r: np.ndarray, N: float, D: float, ks: List[int],
                    kappa: float = 1.0, flow_penalty: float = 0.0) -> Tuple[float, float, np.ndarray]:
    st = np.zeros(len(TARGETS))
    for t in range(len(TARGETS)):
        e = error_per_target(r, N, D, k=ks[t], kappa=kappa, flow_penalty=flow_penalty)[t]
        st[t] = float(np.clip(1.0 - e, 0.0, 1.0))
    return float(PI @ st), float(st.min()), st


def teacher_flow_penalty(H: int) -> float:
    return 0.004 * (1.0 / H - 1.0 / H_TEACHER)


def main() -> None:
    rng = np.random.default_rng(SEED)
    mixes = make_mixes()
    print("=" * 96)
    print("DFV-PD (Round 1) | 部署感知预训练 + 落地蒸馏 | seed=%d" % SEED)
    print("=" * 96)
    print(f"D_TOTAL={D_TOTAL:.0f} | teacher N={T_PRE:.0f}, M=48, E=16, H={H_TEACHER} | "
          f"student N={N_STUDENT:.0f}, M=16, E=12, H={H_STUDENT} | edge budget={L_EDGE_MS:.1f}ms")
    print("deploy targets:", " ".join(f"{TARGET_CN[t]}({PI[i]:.2f})" for i, t in enumerate(TARGETS)))

    print("\n[1] Pretraining mixture under finite source supply (caps)")
    header = (f"{'Mixture':<14}{'r_arm':>6}{'r_dual':>7}{'r_mob':>6}{'r_soft':>7}"
              f"{'r_quad':>7}{'r_hum':>7}{'min_r':>7}{'mean_r':>7}  top sources")
    print(header)
    print("-" * len(header))
    for name, p in mixes.items():
        r = relevance(p)
        top = ", ".join(f"{SOURCES[i]}:{p[i]:.2f}" for i in np.argsort(-p)[:4] if p[i] > 1e-3)
        print(f"{name:<14}" + "".join(f"{x:>7.3f}" for x in r)
              + f"{r.min():>7.3f}{PI @ r:>7.3f}  {top}")

    print("\n[2] Zero-field-fit pretrained teacher success (N=1024,H=10,D=8192)")
    header = (f"{'Mixture':<14}{'ZeroMean':>9}{'Worst':>7}{'r_mean':>7}"
              f"  per-target success (arm/dual/mobile/soft/quad/human)")
    print(header)
    print("-" * len(header))
    teacher_success = {}
    for name, p in mixes.items():
        if name == "scratch":
            D = 0.0
        else:
            D = D_TOTAL
        r = relevance(p)
        mean_s, worst_s, st = success_stats(r, T_PRE, D, k=0)
        teacher_success[name] = (r, st, mean_s, worst_s)
        print(f"{name:<14}{mean_s:>9.3f}{worst_s:>7.3f}{PI @ r:>7.3f}  "
              + "/".join(f"{x:.3f}" for x in st))

    print("\n[3] Field calibration samples needed to reach S>=0.82 per target (student N=384,H=2)")
    header = (f"{'Mixture':<14}{'arm':>5}{'dual':>5}{'mob':>5}{'soft':>5}{'quad':>5}"
              f"{'human':>6}{'sum':>6}{'max':>5}{'post_mean':>10}{'post_worst':>11}{'K<=26':>7}")
    print(header)
    print("-" * len(header))
    post_stats = {}
    for name, p in mixes.items():
        D = 0.0 if name == "scratch" else D_TOTAL
        r = relevance(p)
        kappa = KAPPA_DISTILL if D > 0 else 1.0
        ks = field_samples_needed(r, N_STUDENT, D, kappa=kappa, flow_penalty=teacher_flow_penalty(H_STUDENT))
        mean_s, worst_s, st = success_with_ks(r, N_STUDENT, D, ks, kappa=kappa,
                                              flow_penalty=teacher_flow_penalty(H_STUDENT))
        post_stats[name] = (ks, mean_s, worst_s)
        print(f"{name:<14}" + "".join(f"{k:>5}" for k in ks)
              + f"{sum(ks):>6}{max(ks):>5}{mean_s:>10.3f}{worst_s:>11.3f}"
              + f"{'YES' if sum(ks) <= K_BUDGET else 'NO':>7}")

    print("\n[4] Landing distillation sweep from deploy-aware teacher (D=8192, r from LP)")
    r_deploy = relevance(mixes["deploy_aware"])
    print(f"{'Config':<34}{'N':>5}{'H':>4}{'MeanS':>8}{'WorstS':>8}{'LatEdge':>9}{'Feas<=12':>9}")
    print("-" * 80)
    configs = [
        ("Teacher (no distill)", T_PRE, 48, 16, H_TEACHER, 1.0, 0.0, False),
        ("Teacher flow-only H=2", T_PRE, 48, 16, 2, 1.0, teacher_flow_penalty(2), False),
        ("Student direct (no distill) H=10", N_STUDENT, 16, 12, 10, ETA_DIRECT, 0.0, False),
        ("Student no-flow-distill H=10", N_STUDENT, 16, 12, 10, KAPPA_DISTILL, teacher_flow_penalty(10), True),
        ("Student no-cap-distill N=1024 H=2", T_PRE, 16, 12, 2, KAPPA_DISTILL, teacher_flow_penalty(2), True),
        ("DFV-PD full N=384 H=2", N_STUDENT, 16, 12, H_STUDENT, KAPPA_DISTILL,
         teacher_flow_penalty(H_STUDENT), True),
    ]
    for label, N, M, E, H, kappa, pen, is_distill in configs:
        mean_s, worst_s, _ = success_stats(r_deploy, N, D_TOTAL, k=0, kappa=kappa, flow_penalty=pen)
        lat = latency_ms(N, M, E, H, edge=True)
        ok = lat <= L_EDGE_MS
        print(f"{label:<34}{N:>5.0f}{H:>4d}{mean_s:>8.3f}{worst_s:>8.3f}{lat:>8.2f}ms"
              f"{'YES' if ok else 'NO':>9}")

    print("\n[5] Capacity sweep (distilled student, H=2, deploy-aware mixture)")
    print(f"{'N_s':>5}{'MeanS':>8}{'WorstS':>8}{'LatEdge':>9}{'Feas':>6}")
    print("-" * 38)
    for N in [64, 128, 192, 256, 320, 384, 448, 512]:
        mean_s, worst_s, _ = success_stats(r_deploy, float(N), D_TOTAL, k=0,
                                           kappa=KAPPA_DISTILL,
                                           flow_penalty=teacher_flow_penalty(2))
        lat = latency_ms(float(N), 16, 12, 2, edge=True)
        print(f"{N:>5d}{mean_s:>8.3f}{worst_s:>8.3f}{lat:>8.2f}ms"
              f"{'YES' if lat <= L_EDGE_MS else 'NO':>6}")

    print("\n[6] Pretrain vs field-calibration budget split (deployment-aware mixture)")
    print(f"{'D_pre':>7}{'PretrainCost':>13}{'FieldSamples':>13}{'FieldCost':>10}"
          f"{'TotalCost':>10}{'MeanS':>8}{'WorstS':>8}{'Land':>6}")
    print("-" * 78)
    best_row = None
    for D in [0.0, 256.0, 512.0, 1024.0, 2048.0, 4096.0, 6144.0, 8192.0, 12288.0, 16384.0]:
        if D == 0.0:
            p = np.zeros(len(SOURCES))
            r = relevance(p)
        else:
            p, r = solve_mix(0.6)
        kappa = KAPPA_DISTILL if D > 0 else 1.0
        ks = field_samples_needed(r, N_STUDENT, D, kappa=kappa,
                                  flow_penalty=teacher_flow_penalty(H_STUDENT))
        total_k = sum(ks)
        total_cost = D + FIELD_COST * total_k
        mean_s, worst_s, _ = success_with_ks(r, N_STUDENT, D, ks, kappa=kappa,
                                             flow_penalty=teacher_flow_penalty(H_STUDENT))
        land = (worst_s >= GATE_WORST - 1e-9 and mean_s >= GATE_MEAN - 1e-9
                and total_k <= K_BUDGET)
        if land and (best_row is None or total_cost < best_row[0]):
            best_row = (total_cost, D, total_k)
        print(f"{D:>7.0f}{D:>13.0f}{total_k:>13d}{FIELD_COST * total_k:>10.0f}"
              f"{total_cost:>10.0f}{mean_s:>8.3f}{worst_s:>8.3f}{'YES' if land else 'NO':>6}")
    if best_row:
        print(f"  Minimum total cost landing point: D_pre={best_row[1]:.0f}, "
              f"field={best_row[2]} samples, total={best_row[0]:.0f}")

    print("\n[7] End-to-end ablations at fixed landing budget (D_pre=8192, max 26 field samples)")
    print(f"{'Variant':<40}{'MeanS':>8}{'WorstS':>8}{'LatEdge':>9}{'FieldK':>8}{'Land':>6}")
    print("-" * 79)
    variants = [
        ("DFV-PD Full", mixes["deploy_aware"], D_TOTAL, N_STUDENT, 16, 12, H_STUDENT,
         KAPPA_DISTILL, teacher_flow_penalty(H_STUDENT)),
        ("w/o deploy-aware pretrain (lab-only)",
         mixes["lab_only"], D_TOTAL, N_STUDENT, 16, 12, H_STUDENT,
         KAPPA_DISTILL, teacher_flow_penalty(H_STUDENT)),
        ("w/o deploy-aware pretrain (uniform)",
         mixes["uniform"], D_TOTAL, N_STUDENT, 16, 12, H_STUDENT,
         KAPPA_DISTILL, teacher_flow_penalty(H_STUDENT)),
        ("w/o deploy-aware pretrain (sim-only)",
         mixes["sim_generic"], D_TOTAL, N_STUDENT, 16, 12, H_STUDENT,
         KAPPA_DISTILL, teacher_flow_penalty(H_STUDENT)),
        ("w/o pretrain (scratch+field only)",
         mixes["scratch"], 0.0, N_STUDENT, 16, 12, H_STUDENT,
         1.0, teacher_flow_penalty(H_STUDENT)),
        ("w/o field calibration (k=0)",
         mixes["deploy_aware"], D_TOTAL, N_STUDENT, 16, 12, H_STUDENT,
         KAPPA_DISTILL, teacher_flow_penalty(H_STUDENT)),
        ("w/o flow distillation (H=10)",
         mixes["deploy_aware"], D_TOTAL, N_STUDENT, 16, 12, 10,
         KAPPA_DISTILL, teacher_flow_penalty(10)),
        ("w/o capacity compression (teacher)",
         mixes["deploy_aware"], D_TOTAL, T_PRE, 48, 16, H_TEACHER,
         1.0, 0.0),
        ("w/o knowledge distillation (direct)",
         mixes["deploy_aware"], D_TOTAL, N_STUDENT, 16, 12, 10,
         ETA_DIRECT, 0.0),
    ]
    for label, p, D, N, M, E, H, kappa, pen in variants:
        r = relevance(p)
        if "w/o field calibration" in label:
            ks = [0] * len(TARGETS)
            k_used = 0
        else:
            ks = field_samples_needed(r, N, D, kappa=kappa, flow_penalty=pen)
            k_used = max(ks)
        total_k = sum(ks)
        mean_s, worst_s, _ = success_with_ks(r, N, D, ks, kappa=kappa, flow_penalty=pen)
        lat = latency_ms(N, M, E, H, edge=True)
        gate = (lat <= L_EDGE_MS and worst_s >= GATE_WORST and mean_s >= GATE_MEAN
                and total_k <= K_BUDGET)
        print(f"{label:<40}{mean_s:>8.3f}{worst_s:>8.3f}{lat:>8.2f}ms{total_k:>8d}"
              f"{'YES' if gate else 'NO':>6}")

    print("\n[Key takeaways]")
    rd = relevance(mixes["deploy_aware"])
    rl = relevance(mixes["lab_only"])
    ru = relevance(mixes["uniform"])
    rs = relevance(mixes["sim_generic"])
    print(f"  - Deploy-aware mix raises min coverage to {rd.min():.3f} vs lab-only {rl.min():.3f}, "
          f"uniform {ru.min():.3f}, sim-generic {rs.min():.3f}")
    kd = post_stats["deploy_aware"][0]
    kl = post_stats["lab_only"][0]
    ksc = post_stats["scratch"][0]
    print(f"  - Field samples to reach 0.82/target: deploy-aware={sum(kd)} vs lab-only={sum(kl)} "
          f"vs scratch={sum(ksc)}")
    print(f"  - DFV-PD full landing latency {latency_ms(N_STUDENT,16,12,H_STUDENT):.2f}ms <= "
          f"{L_EDGE_MS:.1f}ms; teacher needs {latency_ms(T_PRE,48,16,H_TEACHER):.2f}ms")
    student_zero_mean, _, _ = success_stats(r_deploy, N_STUDENT, D_TOTAL, k=0,
                                            kappa=KAPPA_DISTILL,
                                            flow_penalty=teacher_flow_penalty(H_STUDENT))
    teacher_zero_mean = teacher_success['deploy_aware'][2]
    print(f"  - Student zero-field mean {student_zero_mean:.3f} vs teacher {teacher_zero_mean:.3f} "
          f"(retains {100 * student_zero_mean / teacher_zero_mean:.1f}% of teacher success) "
          f"while cutting edge latency from {latency_ms(T_PRE,48,16,H_TEACHER):.2f}ms to "
          f"{latency_ms(N_STUDENT,16,12,H_STUDENT):.2f}ms")


if __name__ == "__main__":
    main()
