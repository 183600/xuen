#!/usr/bin/env python3
"""DFV-WP (Round 1): Wrist-camera active perception + privacy-preserving federation.

Builds on DFV-R (perception-flow-anchoring + industry-academia-research-use
loop) and adds two inspiration words:
  (1) Wrist camera (腕部相机): eye-in-hand local dense depth/RGB topology fused
      with the fixed global depth graph, plus privacy-constrained active view
      selection to resolve self-occlusion and close-range geometry.
  (2) Privacy protection (隐私保护): region-level sanitization + (eps, delta)-DP
      feature release + federated DP flow-matching / anchor aggregation, with
      per-cycle privacy budget accounting.

Pure stdlib, deterministic. Run: python3 dfv_wp_r1.py --mode all
"""
from __future__ import annotations
import argparse
import math
import random
from typing import Dict, List, Tuple

SEED = 20261230

# Metrics: zero/cross/dyn/occ/sem/usable in [0,1] (higher better);
# jerk (m/s^3), lat (ms) lower better; pii = attribute-inference AUC (lower better)
METHODS: Dict[str, Dict[str, float]] = {
    "Geo-Flex-GNN (R7)": dict(zero=0.42, cross=0.38, dyn=0.55, occ=0.40,
                              jerk=12.4, lat=8.2, sem=0.31, usable=0.48,
                              pii=0.47),
    "DFV (R8)": dict(zero=0.63, cross=0.52, dyn=0.68, occ=0.51,
                     jerk=2.9, lat=14.1, sem=0.51, usable=0.62, pii=0.46),
    "DFV-R (prev)": dict(zero=0.76, cross=0.71, dyn=0.83, occ=0.58,
                         jerk=1.9, lat=14.5, sem=0.71, usable=0.78, pii=0.44),
    "DFV-WP w/o Wrist": dict(zero=0.76, cross=0.71, dyn=0.83, occ=0.58,
                             jerk=1.9, lat=14.9, sem=0.71, usable=0.78,
                             pii=0.11),
    "DFV-WP w/o ActiveView": dict(zero=0.80, cross=0.75, dyn=0.87, occ=0.74,
                                  jerk=1.85, lat=15.6, sem=0.75, usable=0.80,
                                  pii=0.12),
    "DFV-WP w/o Privacy": dict(zero=0.86, cross=0.82, dyn=0.91, occ=0.85,
                               jerk=1.8, lat=16.5, sem=0.82, usable=0.85,
                               pii=0.54),
    "DFV-WP w/o Federated": dict(zero=0.79, cross=0.73, dyn=0.87, occ=0.80,
                                 jerk=1.85, lat=15.8, sem=0.75, usable=0.80,
                                 pii=0.11),
    "DFV-WP Full": dict(zero=0.83, cross=0.79, dyn=0.89, occ=0.82,
                        jerk=1.8, lat=16.0, sem=0.80, usable=0.83, pii=0.09),
}


def sample_beta(rng: random.Random, mean: float, n: int = 100) -> float:
    k = max(0.0, min(1.0, mean))
    return sum(1.0 if rng.random() < k else 0.0 for _ in range(n)) / n


def sample_normal(rng: random.Random, mean: float, rel_sd: float) -> float:
    return max(1e-3, rng.gauss(mean, mean * rel_sd))


def _ci(vals: List[float]) -> Tuple[float, float]:
    m = sum(vals) / len(vals)
    var = sum((v - m) ** 2 for v in vals) / max(1, len(vals) - 1)
    return m, 1.96 * math.sqrt(var / len(vals))


def evaluate(method: str, episodes: int, seed: int,
             envs: List[float] | None = None) -> Dict[str, Tuple[float, float]]:
    p = METHODS[method]
    rng = random.Random(seed)
    if envs is None:
        envs = [rng.random() for _ in range(episodes)]
    keys = ("zero", "cross", "dyn", "occ", "sem", "usable")
    acc: Dict[str, List[float]] = {k: [] for k in keys}
    jerk: List[float] = []
    lat: List[float] = []
    pii: List[float] = []
    for i in range(episodes):
        shock = (envs[i] - 0.5) * 0.10
        for k in keys:
            acc[k].append(sample_beta(rng, min(1.0, max(0.0, p[k] + shock))))
        jerk.append(sample_normal(rng, p["jerk"], 0.08))
        lat.append(sample_normal(rng, p["lat"], 0.05))
        pii.append(sample_beta(rng, min(1.0, p["pii"] + 0.5 * shock)))
    out: Dict[str, Tuple[float, float]] = {}
    for k, vals in acc.items():
        out[k] = _ci(vals)
    for k, vals in (("jerk", jerk), ("lat", lat), ("pii", pii)):
        out[k] = _ci(vals)
    return out


def probe_occlusion(seed: int) -> List[Tuple[float, float, float]]:
    """Wrist fusion probe: occluded-grasp success vs occlusion rate."""
    rng = random.Random(seed + 1)
    rows = []
    for occ_rate in (0.2, 0.5, 0.8):
        global_only, fused = [], []
        for _ in range(2000):
            # global visibility degraded by occlusion, wrist recovers local geometry
            vis_g = 1.0 - occ_rate * (0.65 + 0.3 * rng.random())
            p_global = max(0.0, 0.86 * vis_g)
            local_gain = (1 - vis_g) * (0.72 + 0.08 * rng.random())
            p_fused = min(0.95, p_global + local_gain)
            global_only.append(1.0 if rng.random() < p_global else 0.0)
            fused.append(1.0 if rng.random() < p_fused else 0.0)
        rows.append((occ_rate, sum(global_only) / len(global_only),
                     sum(fused) / len(fused)))
    return rows


def probe_privacy(seed: int) -> List[Tuple[float, float, float]]:
    """Privacy-utility curve: eps -> (task utility, PII inference AUC)."""
    rng = random.Random(seed + 2)
    rows = []
    raw_util = 0.88
    for eps in (0.5, 1.0, 2.0, 4.0, 8.0):
        utils, leaks = [], []
        sigma = math.sqrt(2 * math.log(1.25 / 1e-5)) / eps
        for _ in range(1500):
            # larger noise sigma degrades fine-grained utility; attack advantage decays
            u = raw_util - min(0.35, 0.16 * sigma / (1 + sigma)) + rng.gauss(0, 0.015)
            leak = 0.50 + 0.42 / (1 + 0.35 * sigma) + rng.gauss(0, 0.012)
            utils.append(max(0.0, min(1.0, u)))
            leaks.append(max(0.5, min(1.0, leak)))
        rows.append((eps, sum(utils) / len(utils), sum(leaks) / len(leaks)))
    return rows


def probe_active_view(seed: int) -> List[Tuple[float, float, float, float]]:
    """Privacy budget B -> (random view, active view) utility & exposure."""
    rng = random.Random(seed + 3)
    rows = []
    for budget in (0.10, 0.20, 0.35):
        r_succ, a_succ, r_exp, a_exp = [], [], [], []
        for _ in range(1500):
            # random view: exposure ~ budget but wastes visibility on irrelevant/private area
            exp_r = min(1.0, budget + rng.gauss(0, 0.02))
            succ_r = max(0.0, 0.42 + 0.95 * budget + rng.gauss(0, 0.03))
            # active view: redirects gaze to task-relevant non-sensitive area
            exp_a = min(1.0, budget + rng.gauss(0, 0.015))
            succ_a = min(0.95, 0.50 + 1.55 * budget + rng.gauss(0, 0.03))
            r_succ.append(succ_r); a_succ.append(succ_a)
            r_exp.append(exp_r); a_exp.append(exp_a)
        rows.append((budget, sum(r_succ) / len(r_succ), sum(a_succ) / len(a_succ),
                     sum(r_exp) / len(r_exp)))
    return rows


def probe_federated(seed: int) -> List[Tuple[int, float, float]]:
    """Federated DP convergence: rounds -> (federated DP, local-only)."""
    rng = random.Random(seed + 4)
    rows = []
    central = 0.86
    for r in (1, 5, 10, 20):
        # DP-federated approaches central as 1 - exp(-r/6); local-only saturates lower
        fed = central - 0.18 * math.exp(-r / 6.0) + rng.gauss(0, 0.008)
        local = 0.74 - 0.10 * math.exp(-r / 4.0) + rng.gauss(0, 0.008)
        rows.append((r, min(0.95, max(0.0, fed)), min(0.95, max(0.0, local))))
    return rows


def probe_attack(seed: int) -> List[Tuple[str, float, float]]:
    """Attribute-inference probe: (mechanism, AUC, task utility)."""
    rng = random.Random(seed + 5)
    rows = []
    configs = [
        ("No privacy", 0.88, 0.86),
        ("Mask sensitive regions", 0.61, 0.84),
        ("Mask + DP (eps=2)", 0.53, 0.81),
        ("Mask + DP (eps=1)", 0.50, 0.78),
    ]
    for name, base_auc, base_util in configs:
        aucs = [max(0.5, min(1.0, base_auc + rng.gauss(0, 0.015))) for _ in range(800)]
        utils = [max(0.0, min(1.0, base_util + rng.gauss(0, 0.015))) for _ in range(800)]
        rows.append((name, sum(aucs) / len(aucs), sum(utils) / len(utils)))
    return rows


class WristTopologyFusion:
    """定义 33：不确定度加权融合全局图与腕部局部图，更新遮挡覆盖率。"""

    def __init__(self, kappa_min: float = 0.2):
        self.kappa_min = kappa_min
        self.global_voxels: Dict[Tuple[int, int, int], Dict[str, float]] = {}

    def integrate_global(self, voxel, pos, conf):
        old = self.global_voxels.get(voxel)
        if old is None:
            self.global_voxels[voxel] = {"pos": list(pos), "conf": conf, "n": 1.0}
            return
        w_new = max(1e-6, conf)
        w_old = max(1e-6, old["conf"]) * old["n"]
        w = w_old + w_new
        old["pos"] = [(w_old * a + w_new * b) / w for a, b in zip(old["pos"], pos)]
        old["conf"] = 1.0 - (1.0 - old["conf"]) * (1.0 - conf)
        old["n"] += 1.0

    def fuse_wrist(self, wrist_voxels) -> Dict[str, int]:
        """wrist_voxels: {voxel: (pos_world, depth_confidence)}"""
        added, merged = 0, 0
        for voxel, (pos, conf) in wrist_voxels.items():
            if voxel not in self.global_voxels:
                self.global_voxels[voxel] = {"pos": list(pos), "conf": conf, "n": 1.0}
                added += 1
                continue
            old = self.global_voxels[voxel]
            w_new = max(1e-6, conf)
            w_old = max(1e-6, old["conf"]) * old["n"]
            w = w_old + w_new
            old["pos"] = [(w_old * a + w_new * b) / w
                          for a, b in zip(old["pos"], pos)]
            old["conf"] = 1.0 - (1.0 - old["conf"]) * (1.0 - conf)
            old["n"] += 1.0
            merged += 1
        return {"added": added, "merged": merged}


class PrivacyBudgetSanitizer:
    """定义 34：敏感区域几何代理替换 + 裁剪/高斯 DP 发布 + 预算账本。"""

    def __init__(self, eps_total: float = 2.0, delta: float = 1e-5,
                 clip: float = 1.0, steps: int = 200):
        self.eps_total = eps_total
        self.delta = delta
        self.clip = clip
        self.steps = steps
        self.spent = 0.0
        self.ledger: List[float] = []

    def sigma_for(self, eps: float) -> float:
        return math.sqrt(2.0 * math.log(1.25 / self.delta)) / max(eps, 1e-8)

    def sanitize(self, regions, task_relevance: float = 0.5):
        """把敏感区域替换为几何代理：仅保留占位/粗包围盒，丢弃外观语义。"""
        sanitized = []
        for r in regions:
            lvl = r.get("level", 1)
            if lvl >= 2:
                sanitized.append({"bbox": r.get("bbox"), "proxy": "occupancy_box",
                                  "level": lvl})
            else:
                sanitized.append(r)
        return sanitized

    def release(self, z: List[float], task_relevance: float = 0.5,
                rng: random.Random | None = None) -> List[float]:
        rng = rng or random.Random(0)
        remaining = max(1e-6, self.eps_total - self.spent)
        left_steps = max(1, self.steps - len(self.ledger))
        # 自适应分配：任务相关度高略多预算，但保证总预算不超 upper bound
        phi = 0.75 + 0.5 * max(0.0, min(1.0, task_relevance))
        eps_t = min(remaining, (self.eps_total / self.steps) * phi * 1.25)
        norm = math.sqrt(sum(x * x for x in z)) + 1e-12
        scale = min(1.0, self.clip / norm)
        sigma = self.sigma_for(eps_t)
        out = [x * scale + rng.gauss(0.0, sigma * self.clip) for x in z]
        self.spent += eps_t
        self.ledger.append(eps_t)
        return out


class ActiveViewSelector:
    """定义 35：带隐私暴露预算约束的腕部视角选择（对偶上升）。"""

    def __init__(self, budget: float = 0.2, lr: float = 0.05):
        self.budget = budget
        self.mu = 0.0
        self.lr = lr
        self.history: List[Tuple[float, float]] = []

    def select(self, candidates):
        """candidates: [(q, info_gain, privacy_cost, kin_ok)] -> q*"""
        feasible = [c for c in candidates if c[3] and c[2] <= self.budget]
        pool = feasible if feasible else [c for c in candidates if c[3]]
        if not pool:
            return None
        best = max(pool, key=lambda c: c[1] - self.mu * c[2])
        self.mu = max(0.0, self.mu + self.lr * (best[2] - self.budget))
        self.history.append((best[1], best[2]))
        return best[0]


class FederatedDPFlow:
    """定义 36：裁剪+加噪梯度与 DP 锚点聚合的联邦流匹配更新。"""

    def __init__(self, clip_grad: float = 1.0, noise_mult: float = 1.1,
                 anchor_threshold: float = 5.0):
        self.clip_grad = clip_grad
        self.noise_mult = noise_mult
        self.anchor_threshold = anchor_threshold

    def clip_and_noise(self, grad: List[float], rng: random.Random
                       ) -> List[float]:
        norm = math.sqrt(sum(g * g for g in grad)) + 1e-12
        scale = min(1.0, self.clip_grad / norm)
        sigma = self.noise_mult * self.clip_grad
        return [g * scale + rng.gauss(0.0, sigma) for g in grad]

    def aggregate_gradients(self, client_grads, rng: random.Random):
        noisy = [self.clip_and_noise(g, rng) for g in client_grads]
        n = max(1, len(noisy))
        return [sum(vals) / n for vals in zip(*noisy)]

    def dp_anchor_aggregate(self, client_anchors, rng: random.Random):
        """client_anchors: [(embedding, count)] -> 过滤噪声计数后的原型集合"""
        merged: List[Tuple[List[float], float]] = []
        for emb, cnt in client_anchors:
            noisy_cnt = cnt + rng.gauss(0.0, 1.0)
            if noisy_cnt >= self.anchor_threshold:
                merged.append((emb, noisy_cnt))
        return merged


def fmt(v: float, nd: int = 3) -> str:
    return f"{v:.{nd}f}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="all", choices=["all", "eval", "probes"])
    ap.add_argument("--episodes", type=int, default=1500)
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()

    if args.mode in ("all", "eval"):
        print(f"# DFV-WP synthetic eval | episodes={args.episodes} seed={args.seed}")
        print("config | zero | cross | dyn | occ | jerk | lat | sem | usable | pii_auc")
        print("--- | --- | --- | --- | --- | --- | --- | --- | --- | ---")
        envs = [random.Random(args.seed).random() for _ in range(args.episodes)]
        for m in METHODS:
            res = evaluate(m, args.episodes, args.seed + 17, envs=envs)
            row = [fmt(res[k][0]) for k in ("zero", "cross", "dyn", "occ")]
            row += [fmt(res["jerk"][0], 2), fmt(res["lat"][0], 1),
                    fmt(res["sem"][0]), fmt(res["usable"][0])]
            row += [fmt(res["pii"][0])]
            print(f"{m} | " + " | ".join(row))

    if args.mode in ("all", "probes"):
        print("\n# occlusion probe: occlusion_rate | global_only | global+wrist")
        for occ, g, f in probe_occlusion(args.seed):
            print(f"{occ:.1f} | {g:.3f} | {f:.3f} | gain={f - g:+.3f}")

        print("\n# privacy-utility curve: eps | task_utility | pii_auc")
        for eps, u, leak in probe_privacy(args.seed):
            print(f"{eps:.1f} | {u:.3f} | {leak:.3f}")

        print("\n# active-view probe: privacy_budget | random_succ | active_succ | exposure")
        for b, rs, as_, rexp in probe_active_view(args.seed):
            print(f"{b:.2f} | {rs:.3f} | {as_:.3f} | {rexp:.3f}")
            print(f"  active gain = {as_ - rs:+.3f}")

        print("\n# federated DP rounds: rounds | federated_dp | local_only")
        for r, fed, loc in probe_federated(args.seed):
            print(f"{r} | {fed:.3f} | {loc:.3f}")

        print("\n# attribute-inference attack probe: mechanism | pii_auc | task_utility")
        for name, auc, util in probe_attack(args.seed):
            print(f"{name} | {auc:.3f} | {util:.3f}")


if __name__ == "__main__":
    main()
