from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Dict, List, Tuple
import numpy as np

# ============================================================
# HSRT-EMBC synthetic self-check
# 分层规划 (L2/L1/L0) + 仿真到现实迁移 (DR + 共形契约 + 在线系统辨识)
# ============================================================

CHUNKS = ["approach", "grasp", "carry", "place", "handoff", "release"]
BASE_DUR = {"approach": 0.8, "grasp": 0.5, "carry": 1.2,
            "place": 0.6, "handoff": 0.9, "release": 0.3}

# ---------- 公共：层次结构 ----------
@dataclass
class Contract:
    chunk: str
    deadline: float
    verify: str
    margin_req: float
    material: str

@dataclass
class Material:
    name: str
    energy: float
    risk: float
    fto: bool
    sim_factor: float
    dr_max: float
    real_mean: float
    real_sd: float
    applies: Tuple[str, ...]

    def applies_to(self, chunk: str) -> bool:
        return chunk in self.applies or "any" in self.applies

MATERIALS: List[Material] = [
    Material("soft_gripper", 0.4, 0.2, True, 1.00, 1.28, 1.12, 0.05, CHUNKS),
    Material("hard_gripper", 0.6, 0.4, True, 0.90, 1.50, 1.25, 0.06, CHUNKS),
    Material("low_impedance", 0.3, 0.2, True, 0.82, 1.92, 1.55, 0.10, CHUNKS),
    Material("high_impedance", 0.5, 0.3, True, 1.05, 1.75, 1.40, 0.08, CHUNKS),
    Material("magnetic_gripper", 0.25, 0.3, False, 0.60, 1.00, 1.00, 0.05, CHUNKS),
]

# ============================================================
# 实验 1：L1 块契约的仿真-现实校准（split conformal）
# ============================================================
def experiment_calibration(seed: int = 20261229):
    rng = np.random.default_rng(seed)
    alpha = 0.01           # 每块允许的 deadline 越界率
    n_cal = 250            # 每块类型的真实标定样本数
    n_test = 6000
    sig_sim = 0.15
    sig_real = 0.20
    # 真实部署相对仿真的隐藏时长膨胀（lognormal，中位 1.35）
    gap_med, gap_sig = 1.35, 0.12

    rows = []
    all_conf_ok = []
    for c in CHUNKS:
        mu = BASE_DUR[c]
        # 仿真标称分布与 95% 分位（旧方案/未校准）
        d_sim_only = mu * math.exp(1.6449 * sig_sim)
        d_fixed = 1.30 * d_sim_only
        # 真实标定集
        g_cal = np.clip(rng.lognormal(math.log(gap_med), gap_sig, n_cal), 1.05, 1.9)
        t_cal = mu * g_cal * rng.lognormal(0.0, sig_real, n_cal)
        scores = t_cal - mu                     # 非一致性分数（单侧上界）
        k = math.ceil((n_cal + 1) * (1.0 - alpha))
        q_hat = np.sort(scores)[k - 1]
        d_conf = mu + q_hat
        # DR 最坏上界（支撑集内保守）
        g_max = 1.9
        d_dr = mu * g_max * math.exp(1.6449 * sig_real)
        # 测试集
        g_te = np.clip(rng.lognormal(math.log(gap_med), gap_sig, n_test), 1.05, 1.9)
        t_te = mu * g_te * rng.lognormal(0.0, sig_real, n_test)
        cov = {
            "仿真标称 q95": float(np.mean(t_te <= d_sim_only)),
            "固定安全系数 1.30": float(np.mean(t_te <= d_fixed)),
            "共形校准": float(np.mean(t_te <= d_conf)),
            "DR 最坏上界": float(np.mean(t_te <= d_dr)),
        }
        rows.append((c, mu, d_sim_only, d_fixed, d_conf, d_dr, cov))
        all_conf_ok.append(t_te <= d_conf)

    # 汇总四种死线策略的覆盖率与死线膨胀（s/块、相对标称）
    names = ["仿真标称 q95", "固定安全系数 1.30", "共形校准", "DR 最坏上界"]
    summary = {}
    # 任务级直接模拟：20000 个 6 块任务，检查 6 块是否全部不越界
    n_mission = 20000
    for nm in names:
        cov = np.mean([r[6][nm] for r in rows])
        dl_ratio = np.mean([{"仿真标称 q95": r[2], "固定安全系数 1.30": r[3],
                             "共形校准": r[4], "DR 最坏上界": r[5]}[nm] / r[1]
                            for r in rows])
        # 每个任务 6 块，逐块抽样真实时长并检查对应死线
        ok_all = np.ones(n_mission, dtype=bool)
        for (c, mu, d_sim, d_fix, d_conf, d_dr, cov_d) in rows:
            D = {"仿真标称 q95": d_sim, "固定安全系数 1.30": d_fix,
                 "共形校准": d_conf, "DR 最坏上界": d_dr}[nm]
            g_m = np.clip(rng.lognormal(math.log(gap_med), gap_sig, n_mission), 1.05, 1.9)
            t_m = mu * g_m * rng.lognormal(0.0, sig_real, n_mission)
            ok_all &= (t_m <= D)
        summary[nm] = {"coverage": float(cov), "deadline_ratio": float(dl_ratio),
                       "mission_deadline_fail": float(1.0 - ok_all.mean())}
    return rows, summary, alpha, n_cal


# ============================================================
# 实验 2：L1 选材 —— 仿真贪心 vs 域随机化鲁棒选材
# ============================================================
def experiment_dr_material(seed: int = 20261229, n_mc: int = 200_000):
    rng = np.random.default_rng(seed + 1)
    def cost(e, r, f):
        return e + 0.5 * f + 0.3 * r

    fto_pool = [m for m in MATERIALS if m.fto]
    # 仿真贪心
    m_sim = min(fto_pool, key=lambda m: cost(m.energy, m.risk, m.sim_factor))
    # DR 最坏（对每个候选在其随机化区间上取上界）
    m_dr = min(fto_pool, key=lambda m: cost(m.energy, m.risk, m.dr_max))

    def evaluate(m: Material):
        f = np.clip(rng.normal(m.real_mean, m.real_sd, n_mc), 0.5, 3.0)
        c = m.energy + 0.5 * f + 0.3 * m.risk
        return {"material": m.name, "true_mean_cost": float(c.mean()),
                "p_tail_factor_gt_1.45": float(np.mean(f > 1.45)),
                "p_cost_gt_1.20": float(np.mean(c > 1.20))}

    return {
        "sim_greedy": {"picked": m_sim.name, **evaluate(m_sim)},
        "dr_robust": {"picked": m_dr.name, **evaluate(m_dr)},
        "magnetic_filtered": not next(m for m in MATERIALS
                                      if m.name == "magnetic_gripper").fto,
    }


# ============================================================
# 实验 3：分层修复 vs 扁平修复（含仿真-现实校准带来的故障率差异）
# ============================================================
def _run_mission(strategy: str, rates: Tuple[float, float, float],
                 rng: np.random.Generator, max_attempts: int = 60,
                 local_retry_budget: int = 2):
    """单次任务仿真。返回 (success, chunk_attempts, compute_units, c_l0, c_l1, c_l2, c_restart)。"""
    p0, p1, p2 = rates
    # 每块尝试的故障类别
    def draw_fault():
        u = rng.random()
        if u < p0:
            return "L0"
        if u < p0 + p1:
            return "L1"
        if u < p0 + p1 + p2:
            return "L2"
        return None

    attempts = 0
    compute = 0.0
    c0 = c1 = c2 = restarts = 0
    k = 0
    local_tries = 0
    n = len(CHUNKS)

    if strategy == "flat_restart":
        # 任何故障都触发 L2 全任务重规划 + 从第 0 块重放
        while k < n and attempts < max_attempts:
            attempts += 1
            f = draw_fault()
            if f is None:
                k += 1
                continue
            # full mission replan + restart
            restarts += 1
            c2 += 1
            compute += 10.0
            k = 0
        return k >= n, attempts, compute, c0, c1, c2, restarts

    while k < n and attempts < max_attempts:
        attempts += 1
        f = draw_fault()
        if f is None:
            k += 1
            local_tries = 0
            continue
        if strategy == "flat_local":
            # 只能 L0 局部重试；L1/L2 故障无法定位/修复
            local_tries += 1
            c0 += 1
            compute += 0.5
            if f != "L0" or local_tries > local_retry_budget:
                return False, attempts, compute, c0, c1, c2, restarts
            continue
        # hierarchical
        if f == "L0":
            c0 += 1; compute += 0.5
        elif f == "L1":
            c1 += 1; compute += 3.0
        else:
            c2 += 1; compute += 10.0
        # 分层修复保留已提交前缀，只重试当前块
        # 下一次循环即为修复后尝试（同 k）
    return k >= n, attempts, compute, c0, c1, c2, restarts


def experiment_hierarchy(seed: int = 20261229, n_ep: int = 4000):
    rng = np.random.default_rng(seed + 2)
    # 校准/DR 后故障率降低；未校准保持高故障率
    rates_cal = (0.06, 0.03, 0.015)
    rates_naive = (0.15, 0.08, 0.04)
    configs = [
        ("flat_local + 校准", "flat_local", rates_cal),
        ("flat_restart + 校准", "flat_restart", rates_cal),
        ("hierarchical 未校准", "hier", rates_naive),
        ("hierarchical + 校准/DR (HSRT)", "hier", rates_cal),
    ]
    out = {}
    for name, strat, rates in configs:
        succ = att = comp = l0 = l1 = l2 = rst = 0
        for _ in range(n_ep):
            ok, a, cu, c0, c1, c2, r = _run_mission(strat, rates, rng)
            succ += int(ok); att += a; comp += cu
            l0 += c0; l1 += c1; l2 += c2; rst += r
        out[name] = {
            "success": succ / n_ep,
            "attempts": att / n_ep,
            "compute_units": comp / n_ep,
            "L0_repairs": l0 / n_ep,
            "L1_repairs": l1 / n_ep,
            "L2_replans": l2 / n_ep,
            "restarts": rst / n_ep,
        }
    return out


# ============================================================
# 实验 4：L0 在线系统辨识 + 残差自适应（仿真到现实）
# ============================================================
def experiment_residual(seed: int = 20261229, steps: int = 300):
    rng = np.random.default_rng(seed + 3)
    theta_true = 0.62
    theta_nom = 1.00
    target = 1.0
    noise_sd = 0.015

    # (a) 仿真标称开环
    y_nom = []
    # (b) 固定保守下界（DR 最坏: theta_min=0.55）
    y_cons = []
    # (c) 在线 RLS 系统辨识 + 残差补偿
    y_ad = []
    theta_hat = theta_nom
    P = 1.0
    lam = 0.99
    theta_hist = []
    for t in range(steps):
        # simulate plant y = theta*u + noise (noise realized before control? use obs)
        eps = rng.normal(0, noise_sd)
        # nominal
        u = target / theta_nom
        y_nom.append(theta_true * u + eps)
        # conservative DR worst-case gain
        u_c = target / 0.55
        y_cons.append(theta_true * u_c + eps)
        # adaptive RLS: observe previous y? use current measurement with regressor u
        u_a = target / theta_hat
        y = theta_true * u_a + eps
        y_ad.append(y)
        # RLS update on (u_a, y)
        k_gain = P * u_a / (lam + u_a * P * u_a)
        theta_hat = theta_hat + k_gain * (y - u_a * theta_hat)
        P = (P - k_gain * u_a * P) / lam
        theta_hist.append(theta_hat)

    tail = slice(steps - 60, steps)
    result = {
        "theta_true": theta_true,
        "nominal_rms_err_tail": float(np.sqrt(np.mean((np.array(y_nom)[tail] - target) ** 2))),
        "conservative_dr_rms_err_tail": float(np.sqrt(np.mean((np.array(y_cons)[tail] - target) ** 2))),
        "adaptive_rms_err_tail": float(np.sqrt(np.mean((np.array(y_ad)[tail] - target) ** 2))),
        "theta_hat_final": float(theta_hist[-1]),
        "theta_abs_err_final": float(abs(theta_hist[-1] - theta_true)),
    }
    # 收敛步数：首次 |theta_hat - theta_true| < 0.05
    conv = next((i for i, v in enumerate(theta_hist) if abs(v - theta_true) < 0.05), None)
    result["steps_to_5pct_theta"] = conv
    return result


def main():
    print("=" * 72)
    print("HSRT-EMBC 合成自检：分层规划 + 仿真到现实迁移")
    print("=" * 72)

    rows, summary, alpha, n_cal = experiment_calibration()
    print(f"\n[实验 1] L1 块契约校准 (alpha={alpha}, n_cal/块={n_cal})")
    print(f"{'chunk':<10}{'mu':>6}{'D_sim':>8}{'D_fix':>8}{'D_conf':>8}{'D_dr':>8}"
          f"{'cov_sim':>9}{'cov_conf':>9}")
    for c, mu, d_sim, d_fix, d_conf, d_dr, cov in rows:
        print(f"{c:<10}{mu:>6.2f}{d_sim:>8.3f}{d_fix:>8.3f}{d_conf:>8.3f}"
              f"{d_dr:>8.3f}{cov['仿真标称 q95']:>9.3f}{cov['共形校准']:>9.3f}")
    print("汇总（测试集 6000/块，6 块任务）:")
    for nm, s in summary.items():
        print(f"  {nm:<18} coverage={s['coverage']:.3f} "
              f"D/mu={s['deadline_ratio']:.2f} "
              f"mission_deadline_fail={s['mission_deadline_fail']:.3f}")

    dr = experiment_dr_material()
    print("\n[实验 2] L1 选材：仿真贪心 vs DR 鲁棒（真值分布下蒙特卡洛）")
    for k, v in dr.items():
        print(f"  {k}: {v}")

    hier = experiment_hierarchy()
    print("\n[实验 3] 分层修复 vs 扁平修复（每种方法 4000 个 6 块任务）")
    print(f"{'strategy':<34}{'succ':>7}{'attempt':>9}{'compute':>9}"
          f"{'L0':>6}{'L1':>6}{'L2':>6}{'restart':>9}")
    for name, m in hier.items():
        print(f"{name:<34}{m['success']:>7.3f}{m['attempts']:>9.2f}"
              f"{m['compute_units']:>9.2f}{m['L0_repairs']:>6.2f}"
              f"{m['L1_repairs']:>6.2f}{m['L2_replans']:>6.2f}{m['restarts']:>9.2f}")

    res = experiment_residual()
    print("\n[实验 4] L0 在线系统辨识 + 残差自适应（隐藏增益 0.62 vs 仿真 1.00）")
    for k, v in res.items():
        print(f"  {k}: {v}")

    print("\n" + "=" * 72)
    print("自检完成：所有指标由本脚本实测生成。")
    print("=" * 72)


if __name__ == "__main__":
    main()
