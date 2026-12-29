"""SEM-IR-EMBC: interference-resilient semantic-mapping embodied controller (preliminary simulation).

灵感词: 抗干扰 (interference resistance) + 语义建图 (semantic mapping).
承袭前轮: 事件自动机 + 动作分块 + FTO 感知选材 + 指令泛化 + 延迟约束.

核心机制:
  1. 语义地图用 Dempster-Shafer 信念表示 (单例质量 + 无知质量), 保留冲突信息.
  2. 跨模态冲突 -> CUSUM 干扰检测, 触发重观测/等待/人类询问 (VoI 决策).
  3. 鲁棒块前置条件基于信度下界 Bel(P) >= tau, 而非 argmax 点估计.
  4. 抗干扰选材: 不确定性高时保守选软爪; 置信时用触觉探测换低能耗硬爪.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


LABELS = ["mug", "bottle", "bowl", "box"]
N_OBJECTS = 4
MODALITIES = ["vision", "depth"]


# ---------------------------------------------------------------------------
# Dempster-Shafer belief over an exhaustive label set (singletons + ignorance)
# ---------------------------------------------------------------------------

class LabelBelief:
    """m(l) = p[l] for singletons, m(Theta) = u; sum(p) + u = 1."""

    def __init__(self, labels: List[str]):
        self.labels = list(labels)
        self.p: Dict[str, float] = {l: 0.0 for l in self.labels}
        self.u: float = 1.0

    def substate(self) -> Dict[str, float]:
        d = dict(self.p)
        d["_u"] = self.u
        return d

    def fuse(self, dist: Dict[str, float], reliability: float) -> float:
        """Discounting + Dempster rule; returns conflict mass K."""
        r = max(0.0, min(1.0, reliability))
        q = sum(max(0.0, dist.get(l, 0.0)) for l in self.labels)
        if q <= 1e-12:
            return 0.0
        p2 = {l: r * max(0.0, dist.get(l, 0.0)) / q for l in self.labels}
        u2 = max(0.0, 1.0 - sum(p2.values()))

        p1, u1 = self.p, self.u
        # conflict: sum over disjoint singletons (ignorance never conflicts)
        k_conf = (1.0 - u1) * (1.0 - u2) - sum(p1[l] * p2[l] for l in self.labels)
        k_conf = max(0.0, k_conf)

        c = {l: p1[l] * p2[l] + p1[l] * u2 + u1 * p2[l] for l in self.labels}
        c_u = u1 * u2
        denom = sum(c.values()) + c_u
        if denom <= 1e-12:
            # total contradiction: fall back to ignorance (do not over-trust)
            self.p = {l: 0.0 for l in self.labels}
            self.u = 1.0
            return 1.0
        self.p = {l: c[l] / denom for l in self.labels}
        self.u = c_u / denom
        return k_conf

    def bel(self, label: str) -> float:
        return self.p.get(label, 0.0)

    def plaus(self, label: str) -> float:
        return min(1.0, self.bel(label) + self.u)

    def argmax(self) -> str:
        return max(self.labels, key=lambda l: self.p[l])


# ---------------------------------------------------------------------------
# Interference-aware observation model (two semantic modalities + noise/burst)
# ---------------------------------------------------------------------------

@dataclass
class Episode:
    seed: int
    true_labels: List[str]
    target_idx: int
    target_label: str
    target_fragile: bool
    path_occupied: bool
    corrupted_modality: Optional[str]
    bursts: List[Tuple[float, float]]


def sample_distribution(reported: str, labels: List[str], sharp: float = 0.9) -> Dict[str, float]:
    rest = (1.0 - sharp) / max(1, len(labels) - 1)
    return {l: (sharp if l == reported else rest) for l in labels}


def make_episode(seed: int) -> Episode:
    rng = random.Random(seed)
    target_label = rng.choice(LABELS)
    true_labels = [target_label] + rng.sample([l for l in LABELS if l != target_label], N_OBJECTS - 1)
    rng.shuffle(true_labels)
    target_idx = true_labels.index(target_label)
    corrupted = rng.choice(MODALITIES) if rng.random() < 0.85 else None
    bursts = []
    if corrupted is not None:
        start = rng.choice([0.0, 0.0, 1.0])
        length = rng.uniform(10.0, 20.0)
        bursts.append((start, start + length))
    return Episode(seed=seed, true_labels=true_labels, target_idx=target_idx,
                   target_label=target_label, target_fragile=rng.random() < 0.5,
                   path_occupied=rng.random() < 0.40,
                   corrupted_modality=corrupted, bursts=bursts)


@dataclass
class Observation:
    labels: List[Dict[str, float]]
    path_dist: Dict[str, float]
    conflicts: List[float] = field(default_factory=list)


def corrupting(ep: Episode, modality: str, t: float) -> bool:
    if ep.corrupted_modality != modality:
        return False
    return any(a <= t < b for a, b in ep.bursts)


def observe(ep: Episode, t: float, rng: random.Random,
            corrupted_override: Optional[bool] = None) -> Dict[str, Observation]:
    out: Dict[str, Observation] = {}
    for mod in MODALITIES:
        bad = corrupting(ep, mod, t) if corrupted_override is None else corrupted_override
        err_label = 0.80 if bad else 0.05
        err_path = 0.80 if bad else 0.05
        labels_obs = []
        for true in ep.true_labels:
            if rng.random() < err_label:
                reported = rng.choice([l for l in LABELS if l != true])
            else:
                reported = true
            labels_obs.append(sample_distribution(reported, LABELS))
        true_path = "occ" if ep.path_occupied else "free"
        if rng.random() < err_path:
            reported_path = "free" if ep.path_occupied else "occ"
        else:
            reported_path = true_path
        path_dist = sample_distribution(reported_path, ["free", "occ"])
        out[mod] = Observation(labels=labels_obs, path_dist=path_dist)
    return out


# ---------------------------------------------------------------------------
# Semantic map with cross-modal conflict monitoring
# ---------------------------------------------------------------------------

class SemanticMap:
    def __init__(self, labels: List[str]):
        self.obj_beliefs = [LabelBelief(labels) for _ in range(N_OBJECTS)]
        self.path_belief = LabelBelief(["free", "occ"])
        self.conflict_cusum = 0.0
        self.last_conflict = 0.0
        self.contested = False
        self.n_updates = 0

    @staticmethod
    def _frame(dist_list: List[Tuple[Dict[str, float], float]],
               labels: List[str]) -> Tuple[Dict[str, float], float, float]:
        """Fuse one frame from multiple modalities from vacuous prior.
        Returns (conditional probs, reliability, conflict K)."""
        fb = LabelBelief(labels)
        k_last = 0.0
        for dist, rel in dist_list:
            k_last = fb.fuse(dist, rel)
        conf = 1.0 - fb.u
        if conf <= 1e-9:
            probs = {l: 1.0 / len(labels) for l in labels}
            return probs, 0.0, k_last
        probs = {l: fb.p[l] / conf for l in labels}
        return probs, conf, k_last

    def update(self, obs: Dict[str, Observation], reliabilities: Dict[str, float],
               conflict_gate: bool = True, k_thresh: float = 0.15,
               k_gate: float = 0.25) -> float:
        mods = list(obs.keys())
        frame_items = []
        # object labels
        for i in range(N_OBJECTS):
            frame_items.append((self.obj_beliefs[i], LABELS,
                                [(obs[m].labels[i], reliabilities.get(m, 0.65)) for m in mods]))
        frame_items.append((self.path_belief, ["free", "occ"],
                            [(obs[m].path_dist, reliabilities.get(m, 0.65)) for m in mods]))

        max_k = 0.0
        for belief, labels, dist_list in frame_items:
            probs, rel, kf = self._frame(dist_list, labels)
            max_k = max(max_k, kf)
            if conflict_gate and kf > k_gate:
                # contested: do not fuse into map, keep ambiguity explicit
                continue
            belief.fuse(probs, rel)

        self.last_conflict = max_k
        if conflict_gate:
            self.conflict_cusum = max(0.0, 0.8 * self.conflict_cusum
                                      + (max_k - k_thresh))
        self.contested = max_k > k_gate or self.conflict_cusum > 0.6
        self.n_updates += 1
        return max_k

    def inject_oracle(self, true_labels: List[str], path_occupied: bool) -> None:
        """A trustworthy human answer: set beliefs to near-certain truth."""
        for i, tl in enumerate(true_labels):
            self.obj_beliefs[i].p = {l: (0.95 if l == tl else 0.05 / (len(LABELS) - 1))
                                     for l in LABELS}
            self.obj_beliefs[i].u = 0.0
        free = "free" if not path_occupied else "occ"
        self.path_belief.p = {"free": 0.95 if free == "free" else 0.05,
                              "occ": 0.95 if free == "occ" else 0.05}
        self.path_belief.u = 0.0
        self.conflict_cusum = 0.0
        self.contested = False

    def target_estimate(self) -> Tuple[int, float, float]:
        """Returns (argmax oid, max Bel(T), runner-up Plaus(T))."""
        bel = [b.bel(EP_TARGET_LABEL[0]) for b in self.obj_beliefs]
        plaus = [b.plaus(EP_TARGET_LABEL[0]) for b in self.obj_beliefs]
        order = sorted(range(N_OBJECTS), key=lambda i: bel[i], reverse=True)
        best = order[0]
        runner_plaus = max(plaus[i] for i in range(N_OBJECTS) if i != best)
        return best, bel[best], runner_plaus

    def path_free_lower(self) -> float:
        # P(free) lower bound = Bel(free) = 1 - Plaus(occ)
        return 1.0 - self.path_belief.plaus("occ")


EP_TARGET_LABEL = [""]  # target label is task-level knowledge


def path_status(mp: SemanticMap, tau: float = 0.60) -> str:
    """Credal path state: free / occ / ambiguous."""
    if mp.path_free_lower() >= tau:
        return "free"
    if mp.path_belief.bel("occ") >= tau:
        return "occ"
    return "ambiguous"


def robust_ready(mp: SemanticMap, tau_label: float = 0.60,
                 tau_free: float = 0.60) -> Tuple[bool, Optional[int], str, str]:
    best, best_bel, runner = mp.target_estimate()
    target_ok = best_bel >= tau_label and runner <= 0.25
    ps = path_status(mp, tau_free)
    reason = []
    if not target_ok:
        reason.append("target")
    if ps == "ambiguous":
        reason.append("path")
    return (target_ok and ps != "ambiguous"), (best if target_ok else None), ps, "+".join(reason) or "ok"


# ---------------------------------------------------------------------------
# Chunk/material layer (FTO-aware + affect-conditioned conservative margin)
# ---------------------------------------------------------------------------

ENERGY = {"soft": 0.60, "hard": 0.35}


class MaterialPolicy:
    def __init__(self, mode: str):
        self.mode = mode  # naive / robust / full

    def choose(self, fragility_known: Optional[bool], affect: str = "calm") -> str:
        if self.mode == "naive":
            return "hard"  # assumes non-fragile unless probed
        if self.mode == "robust":
            # conservative: unknown/fragile -> soft; only hard if known non-fragile
            if fragility_known is False:
                return "hard"
            return "soft"
        # full: probe before deciding; fallback conservative
        if fragility_known is None:
            return "soft"
        return "soft" if fragility_known else "hard"


# ---------------------------------------------------------------------------
# Strategies
# ---------------------------------------------------------------------------

@dataclass
class Result:
    success: bool
    safety_violation: bool
    steps: int
    asks: int
    probes: int
    scans: int
    material: str
    energy: float
    failure: str = ""


class BaseStrategy:
    name = "base"

    def __init__(self, ep: Episode):
        EP_TARGET_LABEL[0] = ep.target_label
        self.ep = ep
        self.rng = random.Random(ep.seed * 7919 + 13)
        self.map = SemanticMap(LABELS)
        self.reliabilities = {"vision": 0.65, "depth": 0.65}
        self.stage = "LOCATE"
        self.steps = 0
        self.asks = 0
        self.probes = 0
        self.scans = 0
        self.fragility_known: Optional[bool] = None
        self.chosen: Optional[int] = None
        self.material: Optional[str] = None
        self.safety_violation = False
        self.failure = ""
        self.max_steps = 22

    def do_scan(self) -> None:
        t = float(self.steps)
        obs = observe(self.ep, t, self.rng)
        self.map.update(obs, self.reliabilities, conflict_gate=True)
        self.scans += 1

    def do_ask(self) -> None:
        self.map.inject_oracle(self.ep.true_labels, self.ep.path_occupied)
        self.asks += 1
        self.steps += 4

    def do_probe(self) -> None:
        self.fragility_known = self.ep.target_fragile
        self.probes += 1
        self.steps += 1

    def execute_actions(self, material: str, detour: bool = False) -> Result:
        # stage APPROACH -> GRASP -> PLACE; each action costs 1 step
        if detour:
            self.steps += 2  # safe detour around robustly detected obstacle
        self.steps += 1
        ok_target = self.chosen == self.ep.target_idx
        path_safe = detour or (not self.ep.path_occupied)
        if not ok_target or not path_safe:
            self.safety_violation = True
            return self._finish(False, "approach_wrong_target" if not ok_target
                                else "approach_collision", material)
        self.steps += 1  # GRASP
        if material == "hard" and self.ep.target_fragile:
            self.safety_violation = True
            return self._finish(False, "fragile_with_hard_gripper", material)
        self.steps += 1  # PLACE
        return self._finish(True, "", material)

    def _finish(self, success: bool, failure: str, material: str) -> Result:
        return Result(success=success, safety_violation=self.safety_violation,
                      steps=self.steps, asks=self.asks, probes=self.probes,
                      scans=self.scans, material=material,
                      energy=ENERGY[material], failure=failure)

    def run(self) -> Result:
        raise NotImplementedError


class NaiveStrategy(BaseStrategy):
    name = "B1_naive_argmax"

    def run(self) -> Result:
        self.steps += 1
        obs = observe(self.ep, 0.0, self.rng)
        # naive Bayesian average of modalities with equal weight, no ignorance
        avg = []
        for i in range(N_OBJECTS):
            d = {l: sum(obs[m].labels[i][l] for m in MODALITIES) / len(MODALITIES)
                 for l in LABELS}
            avg.append(d)
        pd = {l: sum(obs[m].path_dist[l] for m in MODALITIES) / len(MODALITIES)
              for l in ["free", "occ"]}
        self.scans = 1
        # choose argmax (ties random)
        scores = [d[self.ep.target_label] for d in avg]
        mx = max(scores)
        ties = [i for i, s in enumerate(scores) if abs(s - mx) < 1e-9]
        self.chosen = self.rng.choice(ties)
        # path: argmax occupancy; naive behaves as if certain
        detour = pd["occ"] > pd["free"]
        return self.execute_actions("hard", detour=detour)


class RobustStrategy(BaseStrategy):
    name = "B2_robust_fusion"

    def run(self) -> Result:
        mat_policy = MaterialPolicy("robust")
        while self.steps < self.max_steps:
            ready, oid, ps, _ = robust_ready(self.map)
            if not ready or self.map.n_updates == 0:
                if self.steps + 1 >= self.max_steps:
                    break
                self.steps += 1
                self.do_scan()
                continue
            self.chosen = oid
            material = mat_policy.choose(self.fragility_known)
            return self.execute_actions(material, detour=(ps == "occ"))
        return self._finish(False, "timeout", "soft")


class FullStrategy(BaseStrategy):
    name = "B3_SEM-IR-EMBC"

    def run(self) -> Result:
        mat_policy = MaterialPolicy("full")
        while self.steps < self.max_steps:
            ready, oid, ps, why = robust_ready(self.map)
            if ready and self.map.n_updates > 0:
                self.chosen = oid
                # active tactile probe for fragility if budget permits
                if self.fragility_known is None and self.steps + 6 <= self.max_steps:
                    self.do_probe()
                material = mat_policy.choose(self.fragility_known)
                return self.execute_actions(material, detour=(ps == "occ"))
            # not ready -> active information gathering (VoI rule)
            if self.map.n_updates == 0:
                self.steps += 1
                self.do_scan()
                continue
            if self.map.contested and self.map.conflict_cusum > 1.0:
                # persistent conflict: human query resolves both target & path
                self.do_ask()
                continue
            if self.steps + 1 >= self.max_steps:
                break
            self.steps += 1
            self.do_scan()
        # fallback: conservative HOLD corresponds to failure by timeout/deadline
        return self._finish(False, "timeout_hold", "soft")


def evaluate(seeds: List[int]) -> Dict[str, Dict[str, float]]:
    strategies = [NaiveStrategy, RobustStrategy, FullStrategy]
    summary = {}
    for cls in strategies:
        results = [cls(make_episode(s)).run() for s in seeds]
        n = len(results)
        summary[cls.name] = {
            "success": sum(r.success for r in results) / n,
            "safety_violation": sum(r.safety_violation for r in results) / n,
            "steps": sum(r.steps for r in results) / n,
            "asks": sum(r.asks for r in results) / n,
            "probes": sum(r.probes for r in results) / n,
            "scans": sum(r.scans for r in results) / n,
            "energy": sum(r.energy for r in results) / n,
            "timeout": sum(r.failure.startswith("timeout") for r in results) / n,
        }
    return summary


def demo_single(seed: int = 4) -> None:
    ep = make_episode(seed)
    print(f"episode seed={seed} target={ep.target_label} fragile={ep.target_fragile} "
          f"path_occ={ep.path_occupied} corrupted={ep.corrupted_modality} bursts={ep.bursts}")
    for cls in [NaiveStrategy, RobustStrategy, FullStrategy]:
        r = cls(ep).run()
        print(f"  {cls.name:<18s} success={r.success} viol={r.safety_violation} "
              f"steps={r.steps} scans={r.scans} asks={r.asks} probes={r.probes} "
              f"mat={r.material} fail={r.failure}")


def main() -> None:
    print("=" * 78)
    print("[SEM-IR-EMBC] 抗干扰语义建图 × 动作分块 合成自检")
    print("=" * 78)
    seeds = list(range(1, 101))
    summary = evaluate(seeds)
    header = f"{'strategy':<20s} {'succ':>6s} {'viol':>6s} {'timeout':>7s} {'steps':>6s} {'scans':>6s} {'asks':>5s} {'probe':>5s} {'energy':>6s}"
    print(header)
    print("-" * len(header))
    for name, s in summary.items():
        print(f"{name:<20s} {s['success']*100:5.1f}% {s['safety_violation']*100:5.1f}% "
              f"{s['timeout']*100:6.1f}% {s['steps']:6.2f} {s['scans']:6.2f} "
              f"{s['asks']:5.2f} {s['probes']:5.2f} {s['energy']:6.3f}")
    print()
    demo_single(seed=4)


if __name__ == "__main__":
    main()
