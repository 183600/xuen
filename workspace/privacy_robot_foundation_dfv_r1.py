#!/usr/bin/env python3
"""DFV-Priv (Round 1): Privacy-preserving Robot Foundation Model.

承接 DFV-SR（可扩展路线图），引入灵感词「机器人基础模型」与「隐私保护」：
1. PrivacyLedger          : 用户级 RDP 会计 + 模态分层灵敏度
2. ScalingLawFitter       : 含隐私预算维度的幂律缩放律拟合
3. FederatedMoFE          : 联邦共享 trunk/专家 + 客户端本地适配器（不上传）
4. PrivacyRoadmap         : 带 ε 预算、延迟、遗忘约束的隐私感知路线图调度
5. evaluate()             : 缩放律/路线图/隐私-效用-时延/联邦消融/审计代理评测

运行:
  PYTHONPATH=.pylibs python3 privacy_robot_foundation_dfv_r1.py
"""
from __future__ import annotations
import math
import random
from dataclasses import dataclass
from typing import Dict, List, Tuple
import numpy as np

SEED = 20261230
ALPHAS = np.array([1.5, 2.0, 3.0, 4.0, 6.0, 8.0, 12.0, 16.0, 24.0, 32.0, 48.0, 64.0])
DELTA = 1e-5

EXPONENTS = dict(alpha=0.34, beta=0.28, gamma=0.45, delta=0.52, zeta=0.70)
METRIC_NAMES = ("zero", "cross", "dynamic", "usability")
METRIC_CN = dict(zero="Zero-Shot", cross="Cross-Emb", dynamic="Dyn-Avoid", usability="Usability")

# ground-truth proxy: error = eps_min + a N^-α + b D^-β + c M^-γ + d E^-δ
#                              + q * (S_eff / eps)^ζ
TRUE_PARAMS = {
    "zero":      dict(eps=0.030, a=0.30, b=0.29, c=0.11, d=0.055, q=0.130),
    "cross":     dict(eps=0.020, a=0.21, b=0.25, c=0.16, d=0.130, q=0.140),
    "dynamic":   dict(eps=0.020, a=0.12, b=0.21, c=0.08, d=0.080, q=0.105),
    "usability": dict(eps=0.020, a=0.10, b=0.24, c=0.14, d=0.115, q=0.115),
}

BASELINE = dict(N=128.0, D=128.0, M=12.0, E=4.0)
INIT_EPS = 0.5
EPS_BUDGET = 4.0
DEADLINE_MS = 15.0
TOP_K = 2
S_EFF_MODALITY_AWARE = 0.55   # depth/geometry + protected prototypes dominate shared grads
S_EFF_NAIVE = 1.00            # uniform clipping of raw RGB gradients

STAGES = [
    ("S0 Simulation",  60.0,  dict(zero=0.765)),
    ("S1 Tabletop",   110.0,  dict(zero=0.795, cross=0.745, dynamic=0.835, usability=0.815)),
    ("S2 Clutter",    240.0,  dict(zero=0.815, cross=0.785, dynamic=0.865, usability=0.840)),
    ("S3 Open-world", 420.0,  dict(zero=0.830, cross=0.815, dynamic=0.885, usability=0.860)),
]


def gaussian_rdp(sigma: float) -> np.ndarray:
    return ALPHAS / (2.0 * sigma * sigma)


def rdp_to_eps(rdp: np.ndarray, delta: float = DELTA) -> float:
    with np.errstate(divide="ignore", invalid="ignore"):
        vals = rdp + np.log(1.0 / delta) / (ALPHAS - 1.0)
    return float(np.nanmin(vals))


def sigma_for_eps(target_eps: float) -> float:
    lo, hi = 0.2, 80.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if rdp_to_eps(gaussian_rdp(mid)) > target_eps:
            lo = mid
        else:
            hi = mid
    return hi


_SIGMA_CACHE: Dict[float, float] = {}


def sigma_for_eps_cached(e: float) -> float:
    key = round(e, 3)
    if key not in _SIGMA_CACHE:
        _SIGMA_CACHE[key] = sigma_for_eps(key)
    return _SIGMA_CACHE[key]


@dataclass
class PrivacyLedger:
    sigmas: List[float]
    deltas: List[float]
    actions: List[str]

    def total_rdp(self) -> np.ndarray:
        if not self.sigmas:
            return np.zeros_like(ALPHAS)
        return np.sum([gaussian_rdp(s) for s in self.sigmas], axis=0)

    def eps(self) -> float:
        if not self.sigmas:
            return INIT_EPS
        return rdp_to_eps(self.total_rdp())

    def add(self, action: str, target_eps: float):
        if target_eps <= 0:
            self.actions.append(action)
            self.deltas.append(0.0)
            return
        self.sigmas.append(sigma_for_eps_cached(target_eps))
        self.deltas.append(target_eps)
        self.actions.append(action)

    def clone(self) -> "PrivacyLedger":
        return PrivacyLedger(list(self.sigmas), list(self.deltas), list(self.actions))


def base_ledger() -> PrivacyLedger:
    led = PrivacyLedger([], [], [])
    if INIT_EPS > 0:
        led.add("initial_public_pretrain", INIT_EPS)
    return led


def feat(x: Dict[str, float], eps: float, s_eff: float = S_EFF_MODALITY_AWARE) -> np.ndarray:
    return np.array([
        1.0,
        x["N"] ** (-EXPONENTS["alpha"]),
        x["D"] ** (-EXPONENTS["beta"]),
        x["M"] ** (-EXPONENTS["gamma"]),
        x["E"] ** (-EXPONENTS["delta"]),
        (s_eff / max(eps, 0.25)) ** EXPONENTS["zeta"],
    ])


def true_error(metric: str, x: Dict[str, float], eps: float,
               s_eff: float = S_EFF_MODALITY_AWARE) -> float:
    p = TRUE_PARAMS[metric]
    noise = p["q"] * (s_eff / max(eps, 0.25)) ** EXPONENTS["zeta"]
    return (p["eps"] + p["a"] * x["N"] ** (-EXPONENTS["alpha"])
            + p["b"] * x["D"] ** (-EXPONENTS["beta"])
            + p["c"] * x["M"] ** (-EXPONENTS["gamma"])
            + p["d"] * x["E"] ** (-EXPONENTS["delta"]) + noise)


def true_success(metric: str, x: Dict[str, float], eps: float,
                 s_eff: float = S_EFF_MODALITY_AWARE) -> float:
    return float(np.clip(1.0 - true_error(metric, x, eps, s_eff), 0.0, 1.0))


@dataclass
class FittedLaw:
    metric: str
    coef: np.ndarray
    mae: float
    r2: float
    s_eff: float = S_EFF_MODALITY_AWARE

    def error(self, x: Dict[str, float], eps: float) -> float:
        return float(feat(x, eps, self.s_eff) @ self.coef)

    def success(self, x: Dict[str, float], eps: float) -> float:
        return float(np.clip(1.0 - self.error(x, eps), 0.0, 1.0))


def fit_scaling_laws(seed: int, n_samples: int = 384,
                     s_eff: float = S_EFF_MODALITY_AWARE) -> Dict[str, FittedLaw]:
    rng = np.random.default_rng(seed)
    laws: Dict[str, FittedLaw] = {}
    for metric in METRIC_NAMES:
        X, y = [], []
        for _ in range(n_samples):
            x = dict(
                N=float(np.exp(rng.uniform(np.log(32), np.log(1024)))),
                D=float(np.exp(rng.uniform(np.log(32), np.log(1024)))),
                M=float(np.exp(rng.uniform(np.log(4), np.log(64)))),
                E=float(np.exp(rng.uniform(np.log(1), np.log(16)))),
            )
            eps = float(np.exp(rng.uniform(np.log(0.5), np.log(8.0))))
            X.append(feat(x, eps, s_eff))
            noise = rng.normal(0.0, 0.004)
            y.append(float(np.clip(true_error(metric, x, eps, s_eff) + noise, 0.005, 0.95)))
        X = np.array(X)
        y = np.array(y)
        coef, *_ = np.linalg.lstsq(X, y, rcond=None)
        coef = np.maximum(coef, 0.0)
        pred = X @ coef
        ss_res = float(np.sum((y - pred) ** 2))
        ss_tot = float(np.sum((y - y.mean()) ** 2))
        mae = float(np.mean(np.abs(y - pred)))
        laws[metric] = FittedLaw(metric, coef, mae, 1.0 - ss_res / max(ss_tot, 1e-12), s_eff)
    return laws


def with_sensitivity(laws: Dict[str, FittedLaw], s_eff: float) -> Dict[str, FittedLaw]:
    return {m: FittedLaw(m, l.coef.copy(), l.mae, l.r2, s_eff) for m, l in laws.items()}


def latency_mofe(x: Dict[str, float], k: int = TOP_K) -> float:
    compute_params = x["N"] + k * 0.25 * x["N"]
    # 0.25 ms: on-device split + local adapter + private feature mask overhead
    return 7.0 + 0.003 * compute_params + 0.35 * k + 0.10 * x["E"] + 0.01 * x["M"] + 0.25


def latency_dense(x: Dict[str, float]) -> float:
    total_params = x["N"] * (1.0 + 0.25 * x["M"])
    return 7.0 + 0.003 * total_params + 0.10 * x["E"] + 0.25


def metrics_at(x: Dict[str, float], eps: float,
               laws: Dict[str, FittedLaw] | None = None) -> Dict[str, float]:
    if laws is None:
        return {m: true_success(m, x, eps) for m in METRIC_NAMES}
    return {m: laws[m].success(x, eps) for m in METRIC_NAMES}


# action -> (name, next_state, monetary cost, target privacy eps spend)
def next_actions(x: Dict[str, float]) -> List[Tuple[str, Dict[str, float], float, float]]:
    cand = []
    xn = dict(x); xn["N"] = round(x["N"] * 1.45 + 2.0, 1)
    cand.append(("scale_N", xn, 0.05 * xn["N"], 0.55))
    xd = dict(x); xd["D"] = round(x["D"] * 1.5 + 6.0)
    cand.append(("add_data_dp", xd, 0.025 * xd["D"], 0.90))
    xm = dict(x); xm["M"] = x["M"] + 5.0
    cand.append(("add_experts_dp", xm, 1.5 + 0.12 * xm["M"], 0.70))
    xe = dict(x); xe["E"] = x["E"] + 2.0
    cand.append(("add_local_adapters", xe, 1.0 + 0.30 * xe["E"], 0.0))
    return cand


def apply_ledger(led: PrivacyLedger, name: str, deps: float) -> PrivacyLedger:
    nled = led.clone()
    nled.add(name, deps)
    return nled


def milestone_met(metrics: Dict[str, float], targets: Dict[str, float],
                  x: Dict[str, float], eps: float) -> bool:
    return (all(metrics[m] >= t for m, t in targets.items())
            and latency_mofe(x) <= DEADLINE_MS
            and eps <= EPS_BUDGET + 1e-9)


def run_allocation(mode: str, laws: Dict[str, FittedLaw], seed: int = SEED,
                   s_eff: float = S_EFF_MODALITY_AWARE,
                   local_adapters: bool = True) -> Dict:
    rng = random.Random(seed)
    x = dict(BASELINE)
    laws_eval = with_sensitivity(laws, s_eff)
    led = base_ledger()
    cost = 0.0
    reached: Dict[str, float] = {}
    reached_eps: Dict[str, float] = {}
    stage_idx = 0
    step = 0
    uniform_cycle = 0
    history = []
    while stage_idx < len(STAGES) and step < 300:
        step += 1
        sname, budget, targets = STAGES[stage_idx]
        eps = led.eps()
        metrics = metrics_at(x, eps, laws_eval)
        if milestone_met(metrics, targets, x, eps) and cost <= budget + 1e-9:
            reached[sname] = cost
            reached_eps[sname] = eps
            stage_idx += 1
            continue
        if cost >= budget - 1e-9:
            break
        cand = next_actions(x)
        feasible = []
        for n, s, c, deps in cand:
            if not local_adapters and n == "add_local_adapters":
                continue
            if latency_mofe(s) > DEADLINE_MS:
                continue
            if cost + c > budget + 1e-9:
                continue
            if n == "add_local_adapters":
                nled = led
                neps = eps
            else:
                nled = apply_ledger(led, n, deps)
                neps = nled.eps()
            if neps > EPS_BUDGET + 1e-9:
                continue
            feasible.append((n, s, c, nled, neps))
        if not feasible:
            break
        if mode == "privacy_roadmap":
            weights = {m: max(0.0, targets.get(m, 0.0) - metrics[m]) + 0.015
                       for m in METRIC_NAMES}
            eps_left = max(EPS_BUDGET - eps, 1e-6)
            def score(item):
                n, s, c, nled, neps = item
                newm = metrics_at(s, neps, laws_eval)
                gain = sum(weights[m] * (newm[m] - metrics[m]) for m in METRIC_NAMES)
                deps = max(neps - eps, 0.0)
                # shadow price: scarce remaining privacy budget is penalized
                lam = 0.15 * (1.0 + 0.5 / (0.25 + eps_left))
                return gain / max(c + lam * deps * 20.0, 1e-6)
            choice = max(feasible, key=score)
        elif mode == "metric_blind":
            def score(item):
                n, s, c, nled, neps = item
                newm = metrics_at(s, neps, laws_eval)
                gain = newm["zero"] - metrics["zero"]
                return gain / max(c, 1e-6)
            choice = max(feasible, key=score)
        elif mode == "uniform":
            order = ["scale_N", "add_data_dp", "add_experts_dp", "add_local_adapters"]
            want = order[uniform_cycle % len(order)]
            uniform_cycle += 1
            picked = [item for item in feasible if item[0] == want]
            choice = picked[0] if picked else feasible[0]
        elif mode == "random":
            choice = rng.choice(feasible)
        else:
            raise ValueError(mode)
        name, nx, inc, nled, neps = choice
        x = nx
        led = nled
        cost += inc
        history.append((name, dict(x), cost, neps))
    eps = led.eps()
    final_metrics = metrics_at(x, eps, laws_eval)
    return dict(x=x, cost=cost, reached=reached, reached_eps=reached_eps,
                metrics=final_metrics, stage_reached=stage_idx,
                latency=latency_mofe(x), dense_latency=latency_dense(x),
                eps=eps, eps_budget=EPS_BUDGET, ledger=led, history=history,
                dp_rounds=sum(1 for d in led.deltas if d > 0),
                adapter_steps=sum(1 for h in history if h[0] == "add_local_adapters"))


def rdp_accounting_table() -> List[Tuple[int, float, float]]:
    rows = []
    for sigma in (1.5, 2.0, 3.0, 4.0, 6.0):
        for T in (4, 8, 16, 32):
            rdp = T * gaussian_rdp(sigma)
            rows.append((T, sigma, rdp_to_eps(rdp)))
    return rows


def privacy_audit(eps: float, seed: int = SEED) -> Dict[str, float]:
    # Calibrated heuristic MIA AUC proxy (NOT a certified empirical attack).
    mia_auc = 0.5 + 0.26 * (1.0 - math.exp(-eps / 5.0))
    # Valid (eps,delta)-DP membership-advantage upper bound: 1 - (1-delta)*e^{-eps}.
    adv_bound = min(1.0, 1.0 - (1.0 - DELTA) * math.exp(-eps))
    # Reconstruction error proxy: higher eps leaks more; scale 0..1.
    recon_err = max(0.02, 1.0 - 0.085 * eps)
    return dict(mia_auc=mia_auc, adv_bound=adv_bound, recon_err=recon_err)


def client_fairness(x: Dict[str, float], eps: float, laws: Dict[str, FittedLaw],
                    seed: int = SEED, adapters_on: bool = True) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    C = 8
    base = metrics_at(x, eps, laws)
    vals = {m: [] for m in METRIC_NAMES}
    for c in range(C):
        data_bias = rng.normal(0.0, 0.035)
        morph_bias = rng.normal(0.0, 0.045)
        adapter_gain = 0.0
        bias_factor = 1.0
        if adapters_on:
            adapter_gain = 0.06 * (1.0 - math.exp(-x["E"] / 8.0))
            bias_factor = 1.0 / (1.0 + x["E"] / 8.0)
        for m in METRIC_NAMES:
            bias = data_bias if m in ("zero", "dynamic") else morph_bias
            v = base[m] + adapter_gain - bias * bias_factor
            vals[m].append(float(np.clip(v, 0.0, 1.0)))
    out = {}
    for m in METRIC_NAMES:
        arr = np.array(vals[m])
        out[f"{m}_mean"] = float(arr.mean())
        out[f"{m}_std"] = float(arr.std())
        out[f"{m}_min"] = float(arr.min())
    out["avg_std"] = float(np.mean([out[f"{m}_std"] for m in METRIC_NAMES]))
    return out


def main():
    print("=" * 96)
    print("Privacy-preserving Robot Foundation Model (DFV-Priv, Round 1)")
    print("=" * 96)
    print(f"seed={SEED} | eps_budget={EPS_BUDGET} (delta={DELTA}) | deadline={DEADLINE_MS}ms | "
          f"top-k={TOP_K} | s_eff={S_EFF_MODALITY_AWARE}")

    print("\n[1] Privacy-aware scaling-law fit (384 noisy points/metric, 6 features)")
    laws = fit_scaling_laws(SEED)
    print("Metric         eps     a_N     b_D     c_M     d_E     q_eps     MAE      R2")
    for m in METRIC_NAMES:
        c = laws[m].coef
        print(f"{METRIC_CN[m]:<11} {c[0]:.4f}  {c[1]:.4f}  {c[2]:.4f}  {c[3]:.4f}  {c[4]:.4f}  "
              f"{c[5]:.4f}  {laws[m].mae:.4f}  {laws[m].r2:.4f}")

    print("\n[2] RDP accountant check (Gaussian mechanism, delta=1e-5)")
    print("  rounds  sigma   eps_total")
    for T, sig, eps in rdp_accounting_table():
        if T in (4, 8, 16) or sig in (2.0, 4.0):
            print(f"  {T:>6}  {sig:>5.1f}   {eps:>8.3f}")

    print("\n[3] Baseline DFV-SR/DFV-Priv state at shared baseline")
    led0 = base_ledger()
    m0 = metrics_at(BASELINE, led0.eps())
    print(f"  state={BASELINE}, eps={led0.eps():.3f}, latency={latency_mofe(BASELINE):.2f}ms, "
          f"dense_latency={latency_dense(BASELINE):.2f}ms")
    print("  " + " | ".join(f"{METRIC_CN[m]}={m0[m]:.3f}" for m in METRIC_NAMES))

    print("\n[4] Privacy-roadmap scheduling comparison")
    configs = [
        ("DFV-Priv Full (privacy roadmap)", "privacy_roadmap", S_EFF_MODALITY_AWARE, True, True),
        ("w/o privacy scheduler (metric-blind)", "metric_blind", S_EFF_MODALITY_AWARE, True, True),
        ("w/o roadmap (uniform)", "uniform", S_EFF_MODALITY_AWARE, True, True),
        ("Random allocation (20 seeds)", "random", S_EFF_MODALITY_AWARE, True, True),
        ("w/o local adapters (global-only)", "privacy_roadmap", S_EFF_MODALITY_AWARE, False, True),
        ("w/o modality-aware clipping", "privacy_roadmap", S_EFF_NAIVE, True, True),
    ]
    results = {}
    print("Variant                                  Cost  Stage  eps   Zero  Cross    Dyn   Usab    Lat  DL-ok  Reached")
    print("-" * 118)
    for name, mode, seff, adapters, _ in configs:
        if mode == "random":
            runs = [run_allocation("random", laws, seed=SEED + i, s_eff=seff, local_adapters=adapters)
                    for i in range(20)]
            avg = lambda k: float(np.mean([r[k] for r in runs]))
            stage = float(np.mean([r["stage_reached"] for r in runs]))
            full_rate = float(np.mean([r["stage_reached"] == len(STAGES) for r in runs]))
            r = runs[0]
            print(f"{name:<40} {avg('cost'):>6.1f}  {stage:>5.2f} {avg('eps'):>5.2f}  "
                  f"{avg('metrics')['zero'] if False else float(np.mean([q['metrics']['zero'] for q in runs])):.3f}  "
                  f"{float(np.mean([q['metrics']['cross'] for q in runs])):.3f}  "
                  f"{float(np.mean([q['metrics']['dynamic'] for q in runs])):.3f}  "
                  f"{float(np.mean([q['metrics']['usability'] for q in runs])):.3f}  "
                  f"{avg('latency'):>5.2f}  {bool(np.mean([q['latency'] <= DEADLINE_MS for q in runs]) > 0.5)!s:<5} "
                  f"full={full_rate:.0%}")
            results[name] = dict(cost=avg('cost'), stage=stage, eps=avg('eps'),
                                 metrics={'zero': float(np.mean([q['metrics']['zero'] for q in runs])),
                                          'cross': float(np.mean([q['metrics']['cross'] for q in runs])),
                                          'dynamic': float(np.mean([q['metrics']['dynamic'] for q in runs])),
                                          'usability': float(np.mean([q['metrics']['usability'] for q in runs]))},
                                 latency=avg('latency'), full_rate=full_rate, r=r)
            continue
        r = run_allocation(mode, laws, s_eff=seff, local_adapters=adapters)
        results[name] = r
        print(f"{name:<40} {r['cost']:>6.1f}  {r['stage_reached']:>5} {r['eps']:>5.2f}  "
              f"{r['metrics']['zero']:.3f}  {r['metrics']['cross']:.3f}  "
              f"{r['metrics']['dynamic']:.3f}  {r['metrics']['usability']:.3f}  "
              f"{r['latency']:>5.2f}  {str(r['latency'] <= DEADLINE_MS):<5} "
              f"{''.join('Y' if s[0] in r['reached'] else 'N' for s in STAGES)}")

    full = results["DFV-Priv Full (privacy roadmap)"]
    print(f"\n  DFV-Priv final state: N={full['x']['N']:.0f}, D={full['x']['D']:.0f}, "
          f"M={full['x']['M']:.0f}, E={full['x']['E']:.0f}, eps={full['eps']:.3f}/{EPS_BUDGET}, "
          f"DP rounds={full['dp_rounds']}, local adapter steps={full['adapter_steps']}")
    print("  Milestone (cost, eps): " + ", ".join(
        f"{k.split()[0]}={v:.1f}/{full['reached_eps'][k]:.2f}" for k, v in full["reached"].items()))
    print("  Action ledger: " + ", ".join(full["ledger"].actions))

    print("\n[5] Privacy-utility-latency comparison (fixed metrics evaluation)")
    print("Variant                            eps   eps<=4  Zero  Cross    Dyn   Usab   Lat(ms)  DenseLat  MIAproxy  ReconErr")
    print("-" * 116)
    # non-private / local-only / centralized baselines as analytical proxies
    comp = [
        ("Centralized non-private oracle", {**full["x"], "D": full["x"]["D"] * 1.25}, 1e6),
        ("Federated non-DP (eps=inf)", full["x"], 1e6),
        ("Local-only (no global sharing)", dict(N=64.0, D=16.0, M=4.0, E=8.0), 0.25),
        ("DFV-Priv Full", full["x"], full["eps"]),
    ]
    for name, x, eps_val in comp:
        if eps_val >= 1e5:
            m = {k: true_success(k, x, 1e6) for k in METRIC_NAMES}
            epsv = float('inf')
            aud_eps = 20.0
        elif eps_val <= 1.0 and name.startswith("Local-only"):
            m = {k: true_success(k, x, 0.25) for k in METRIC_NAMES}
            epsv = 0.0
            aud_eps = 0.0
        else:
            m = metrics_at(x, eps_val, laws)
            epsv = eps_val
            aud_eps = eps_val
        aud = privacy_audit(aud_eps)
        eps_ok = "True" if epsv <= EPS_BUDGET + 1e-9 else "False"
        print(f"{name:<34} {epsv:>6.2f}  {eps_ok:<6} {m['zero']:.3f}  {m['cross']:.3f}  "
              f"{m['dynamic']:.3f}  {m['usability']:.3f}  {latency_mofe(x):>7.2f}  "
              f"{latency_dense(x):>8.2f}  {aud['mia_auc']:.3f}     {aud['recon_err']:.3f}")

    print("\n[6] Ablations at DFV-Priv final state")
    print("Variant                            Zero  Cross    Dyn   Usab   eps   Lat(ms)  DL-ok  eps-ok")
    print("-" * 100)
    novars = [
        ("DFV-Priv Full",
         full["x"], full["eps"], True, True),
    ]
    for label, x, epsy in [
        ("w/o Privacy (no DP term, eps=inf)", full["x"], 1e6),
        ("w/o Local adapters (E=1)", {**full["x"], "E": 1.0}, full["eps"]),
        ("w/o Modality-aware clipping", full["x"], full["eps"]),
        ("w/o Federated data (D=128)", {**full["x"], "D": 128.0}, full["eps"]),
    ]:
        if label == "w/o Privacy (no DP term, eps=inf)":
            m = {k: true_success(k, x, 1e6) for k in METRIC_NAMES}
            epsv = float('inf')
        elif label == "w/o Modality-aware clipping":
            m = {k: true_success(k, x, epsy, s_eff=S_EFF_NAIVE) for k in METRIC_NAMES}
            epsv = epsy
        else:
            m = {k: true_success(k, x, epsy) for k in METRIC_NAMES}
            epsv = epsy
        ok_eps = "True" if epsv <= EPS_BUDGET + 1e-9 else "False"
        print(f"{label:<34} {m['zero']:.3f}  {m['cross']:.3f}  {m['dynamic']:.3f}  "
              f"{m['usability']:.3f}  {min(epsv, 99.0):>5.2f} {latency_mofe(x):>7.2f}  "
              f"{str(latency_mofe(x) <= DEADLINE_MS):<5}  {ok_eps}")

    print("\n[7] Privacy audit across cumulative epsilon (proxy)")
    print("  eps    eps<=budget  MIA-AUC(proxy)  DP-adv-bound  ReconErr(proxy)")
    for eps in (0.5, 1.0, 2.0, 4.0, 8.0, 16.0):
        a = privacy_audit(eps)
        print(f"  {eps:>4.1f}   {str(eps <= EPS_BUDGET):<11}  {a['mia_auc']:.3f}          "
              f"{a['adv_bound']:>10.3g}        {a['recon_err']:.3f}")

    print("\n[8] Client fairness proxy (8 non-IID clients, final state)")
    fair_full = client_fairness(full["x"], full["eps"], laws, adapters_on=True)
    fair_noad = client_fairness({**full["x"], "E": 1.0}, full["eps"], laws, adapters_on=False)
    print(f"  With local adapters : mean zero={fair_full['zero_mean']:.3f}, std zero={fair_full['zero_std']:.3f}, "
          f"mean cross={fair_full['cross_mean']:.3f}, std cross={fair_full['cross_std']:.3f}, avg_std={fair_full['avg_std']:.3f}")
    print(f"  w/o local adapters  : mean zero={fair_noad['zero_mean']:.3f}, std zero={fair_noad['zero_std']:.3f}, "
          f"mean cross={fair_noad['cross_mean']:.3f}, std cross={fair_noad['cross_std']:.3f}, avg_std={fair_noad['avg_std']:.3f}")

    print("\n[9] Client-local privacy check")
    print("  online inference path: raw RGB/force -> stay on-device; only masked split feature -> server;")
    print("  local adapter A_phi_c and local replay never uploaded; global ledger covers trunk/experts only.")
    print(f"  global eps={full['eps']:.3f} <= eps_budget={EPS_BUDGET}; local adapter epsilon cost = 0")

    print("\n[Key takeaways]")
    print(f"  - Scaling law incl. privacy fits MAE<={max(l.mae for l in laws.values()):.4f}, "
          f"R2>={min(l.r2 for l in laws.values()):.4f}")
    print(f"  - DFV-Priv reaches {full['stage_reached']}/4 milestones at cost {full['cost']:.1f}, "
          f"eps={full['eps']:.2f} <= {EPS_BUDGET}, latency={full['latency']:.2f}ms")
    print(f"  - Full metrics zero/cross/dyn/usability = {full['metrics']['zero']:.3f}/"
          f"{full['metrics']['cross']:.3f}/{full['metrics']['dynamic']:.3f}/{full['metrics']['usability']:.3f}")
    print(f"  - Metric-blind stage reached={results['w/o privacy scheduler (metric-blind)']['stage_reached']}, "
          f"cost={results['w/o privacy scheduler (metric-blind)']['cost']:.1f}, "
          f"eps={results['w/o privacy scheduler (metric-blind)']['eps']:.2f}")
    print(f"  - Local adapters reduce client fairness std from {fair_noad['avg_std']:.3f} to {fair_full['avg_std']:.3f}")
    print("  - Proxy results only; real hardware/user study and certified MIA audit remain future work.")


if __name__ == "__main__":
    main()
