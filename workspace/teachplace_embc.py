from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional
import numpy as np


# ==================== 1. 放置规范与示教块 ====================

@dataclass
class PlacementSpec:
    name: str
    tolerance_xy: float = 0.008
    tolerance_yaw: float = 0.03
    force_limit: float = 12.0
    fragile: bool = False
    hold_time: float = 0.3


@dataclass
class DemoChunk:
    demo_id: int
    phase: str                 # approach / align / seat / release
    context: np.ndarray        # 几何 + 指令 + 表面上下文
    action: np.ndarray         # [dx, dy, dyaw] 相对放置修正
    material: str = "soft_gripper"
    affect: str = "calm"
    success: bool = True


@dataclass
class AffectProfile:
    label: str
    margin: float
    speed: float
    noise: float
    ask_cost: float

    @staticmethod
    def get(label: str) -> "AffectProfile":
        return {
            "calm": AffectProfile("calm", 0.10, 1.00, 1.00, 0.5),
            "anxious": AffectProfile("anxious", 0.25, 0.55, 0.85, 0.3),
            "excited": AffectProfile("excited", 0.12, 1.10, 1.15, 0.4),
            "fatigued": AffectProfile("fatigued", 0.18, 0.70, 1.05, 0.6),
        }[label]


LATENCY_PROFILES = {
    "LAN": {"eff": 0.05, "delay": 0.02},
    "WiFi": {"eff": 0.30, "delay": 0.12},
    "Congested": {"eff": 0.75, "delay": 0.80},
    "Skew": {"eff": 0.85, "delay": 0.80},
}


# ==================== 2. 可验证放置谓词（承袭事件自动机分块） ====================

def event_automaton_segment(events: List[str]) -> List[str]:
    """把放置示教事件序列切成 phase 块。"""
    transitions = {
        "reach_target": ("approach", "align"),
        "align_done": ("align", "seat"),
        "contact_ok": ("seat", "seat"),
        "seat_ok": ("seat", "release"),
        "release_ok": ("release", "done"),
    }
    phase = "approach"
    phases: List[str] = []
    for ev in events:
        if ev not in transitions:
            continue
        src, dst = transitions[ev]
        phases.append(src)
        phase = dst
    if phase != "done":
        phases.append(phase)
    return phases


def placement_predicate(err_norm: float, force: float, spec: PlacementSpec,
                        stable: bool) -> bool:
    return bool(err_norm <= 1.0 and force <= spec.force_limit and stable)


# ==================== 3. 真实放置环境（合成基准） ====================

class PlacementEnv:
    """隐藏的真实放置修正量 + 执行噪声 + 接触力模型。"""

    PHASES = ("approach", "align", "seat", "release")

    def __init__(self, seed: int = 0):
        self.rng = np.random.default_rng(seed)
        self.W = self.rng.normal(0.0, 0.010, size=(len(self.PHASES), 3, 6))
        self.b = self.rng.normal(0.0, 0.004, size=(len(self.PHASES), 3))
        self.family_centers = np.array([
            [0.15, 0.55, 0.20, 0.10, 0.15, 0.10],
            [0.45, 0.25, 0.60, 0.20, 0.55, 0.20],
            [0.75, 0.70, 0.35, 0.55, 0.80, 0.65],
        ])

    def sample_context(self, mode: str = "id") -> np.ndarray:
        if mode == "id":
            c = self.family_centers[self.rng.integers(len(self.family_centers))]
            return np.clip(c + self.rng.normal(0, 0.05, size=6), 0.0, 1.0)
        if mode == "ood":
            # 未见几何/表面组合 + 未见指令嵌入区域
            c = np.array([self.rng.uniform(0.55, 0.95), self.rng.uniform(0.05, 0.25),
                          self.rng.uniform(0.05, 0.25), self.rng.uniform(0.55, 0.95),
                          self.rng.uniform(0.85, 1.0), self.rng.uniform(0.85, 1.0)])
            return np.clip(c + self.rng.normal(0, 0.03, size=6), 0.0, 1.0)
        raise ValueError(mode)

    def true_action(self, ctx: np.ndarray, phase: str,
                    bias: Optional[np.ndarray] = None) -> np.ndarray:
        pi = self.PHASES.index(phase)
        base = self.W[pi] @ ctx + self.b[pi]
        # 接触-几何非线性耦合
        nonlin = np.array([
            0.004 * np.sin(2.5 * ctx[0] + 1.5 * ctx[1]),
            0.004 * np.sin(2.0 * ctx[2] + 2.0 * ctx[3]),
            0.007 * np.cos(2.0 * ctx[0] + 1.0 * ctx[4]),
        ])
        out = base + nonlin
        return out if bias is None else out + bias

    def execute(self, pred: np.ndarray, truth: np.ndarray, spec: PlacementSpec,
                affect: AffectProfile, latency: str, rng: np.random.Generator):
        lp = LATENCY_PROFILES[latency]
        scale = (1.0 + 1.2 * lp["eff"]) * affect.noise
        noise = np.array([rng.normal(0, spec.tolerance_xy * 0.18 * scale),
                          rng.normal(0, spec.tolerance_xy * 0.18 * scale),
                          rng.normal(0, spec.tolerance_yaw * 0.18 * scale)])
        err = pred + noise - truth
        err_norm = float(np.sqrt((err[0] / spec.tolerance_xy) ** 2
                                 + (err[1] / spec.tolerance_xy) ** 2
                                 + (err[2] / spec.tolerance_yaw) ** 2) / np.sqrt(3.0))
        force = 4.0 + 7.0 * err_norm + rng.normal(0, 0.4)
        stable = bool(err_norm <= 1.0 and rng.random() > 0.03 * max(0.0, err_norm - 0.7))
        return err_norm, force, stable

    def make_demos(self, n: int = 36, seed: int = 1) -> List[DemoChunk]:
        rng = np.random.default_rng(seed)
        demos: List[DemoChunk] = []
        for j in range(n):
            ctx = self.sample_context("id")
            for phase in ("seat", "release"):
                truth = self.true_action(ctx, phase)
                noisy = truth + rng.normal(0, 0.0010, size=3)
                demos.append(DemoChunk(j, phase, ctx.copy(), noisy,
                                       material="soft_gripper",
                                       affect="calm", success=True))
        return demos


# ==================== 4. 示教检索 + 保形释放门 ====================

def mode_bias(mode: str, rng: np.random.Generator) -> np.ndarray:
    if mode == "id":
        return rng.normal(0.0, 0.0015, size=3)
    return np.array([0.012, -0.010, 0.020]) + rng.normal(0.0, 0.0015, size=3)


def normalize_error(err: np.ndarray, spec: PlacementSpec) -> float:
    return float(np.sqrt(((err[0] / spec.tolerance_xy) ** 2
                          + (err[1] / spec.tolerance_xy) ** 2
                          + (err[2] / spec.tolerance_yaw) ** 2) / 3.0))


class DemoRetriever:
    """相位条件化的多模态示教检索器；输出预测与最近邻距离。"""

    def __init__(self, demos: List[DemoChunk], phase_aware: bool = True,
                 k: int = 3, temp: float = 0.35):
        self.demos = [d for d in demos if d.success]
        self.phase_aware = phase_aware
        self.k = k
        self.temp = temp
        self.q_hat: Dict[str, float] = {}

    def _candidates(self, phase: str) -> List[DemoChunk]:
        if self.phase_aware:
            return [d for d in self.demos if d.phase == phase]
        return self.demos

    def predict(self, ctx: np.ndarray, phase: str) -> Tuple[np.ndarray, float]:
        cands = self._candidates(phase)
        dists = np.array([np.linalg.norm(ctx - d.context) for d in cands])
        idx = np.argsort(dists)[:min(self.k, len(cands))]
        dmin = float(dists[idx[0]])
        w = np.exp(-dists[idx] / self.temp)
        w = w / w.sum()
        actions = np.stack([cands[i].action for i in idx])
        return np.sum(w[:, None] * actions, axis=0), dmin

    def conformal_calibrate(self, env: PlacementEnv, spec: PlacementSpec,
                            n_calib: int = 60, alpha: float = 0.10,
                            seed: int = 7) -> Dict[str, float]:
        rng = np.random.default_rng(seed)
        scores: Dict[str, List[float]] = {p: [] for p in ("seat", "release")}
        for _ in range(n_calib):
            ctx = env.sample_context("id")
            for phase in scores:
                pred, _ = self.predict(ctx, phase)
                err = pred - env.true_action(ctx, phase)
                scores[phase].append(normalize_error(err, spec))
        for phase, sc in scores.items():
            self.q_hat[phase] = float(np.quantile(sc, 1.0 - alpha))
        return self.q_hat


class TeachPlaceController:
    """示教检索 + 保形门 + 局部搜索/主动示范请求。"""

    def __init__(self, retriever: DemoRetriever, spec: PlacementSpec,
                 alpha_gate: float = 0.95, search_steps: int = 3,
                 probe_gain: float = 0.45, search_decay: float = 0.72,
                 human_success: float = 0.90, use_gate: bool = True,
                 use_search: bool = True, use_ask: bool = True):
        self.ret = retriever
        self.spec = spec
        self.alpha_gate = alpha_gate
        self.search_steps = search_steps
        self.probe_gain = probe_gain
        self.search_decay = search_decay
        self.human_success = human_success
        self.use_gate = use_gate
        self.use_search = use_search
        self.use_ask = use_ask

    def run_episode(self, env: PlacementEnv, ctx: np.ndarray,
                    affect: AffectProfile, latency: str,
                    rng: np.random.Generator,
                    bias: Optional[np.ndarray] = None) -> Dict[str, float]:
        truth = env.true_action(ctx, "release", bias)
        pred, dmin = self.ret.predict(ctx, "release")
        raw_pred, dmin0 = pred.copy(), dmin
        q = self.ret.q_hat.get("release", 0.5)
        lp = LATENCY_PROFILES[latency]
        times = 1.0 / affect.speed + 0.35 * lp["delay"]
        asks = 0
        searches = 0
        released = False

        def uncertainty() -> float:
            return (q * (1.0 + 6.0 * dmin)
                    * (1.0 + 1.1 * lp["eff"]) * (0.85 + 0.3 * affect.margin))

        u0 = (q * (1.0 + 6.0 * dmin0)
              * (1.0 + 1.1 * lp["eff"]) * (0.85 + 0.3 * affect.margin))
        raw_err = normalize_error(raw_pred - truth, self.spec)
        pre_covered = float(raw_err <= u0)

        def gate_ok() -> bool:
            tol = 1.0 - affect.margin - 0.12 * lp["eff"]
            return uncertainty() <= max(0.15, tol)

        if not self.use_gate or gate_ok():
            released = True
        else:
            if self.use_search:
                for _ in range(self.search_steps):
                    searches += 1
                    times += 0.45 / affect.speed + 0.2 * lp["delay"]
                    # 接触探测给出误差方向的部分信息
                    correction = (self.probe_gain * (truth - pred)
                                  + rng.normal(0, self.spec.tolerance_xy * 0.12, 3))
                    pred = pred + correction
                    dmin *= self.search_decay
                    if gate_ok():
                        released = True
                        break
            if not released and self.use_ask:
                asks += 1
                times += 2.0 * affect.ask_cost + 0.5 * lp["delay"]
                if rng.random() < self.human_success:
                    pred = truth + rng.normal(0, 0.001, 3)
                    released = True
            elif not released and not self.use_search and not self.use_ask:
                released = False

        if not released:
            return {"success": 0.0, "unsafe_release": 0.0, "released": 0.0,
                    "err": 2.0, "force": 0.0, "time": times, "asks": asks,
                    "searches": searches, "covered": pre_covered}

        err_norm, force, stable = env.execute(pred, truth, self.spec, affect,
                                              latency, rng)
        success = placement_predicate(err_norm, force, self.spec, stable)
        unsafe = (err_norm > 1.0) or (force > self.spec.force_limit)
        covered = pre_covered
        return {"success": float(success), "unsafe_release": float(unsafe),
                "released": 1.0, "err": err_norm, "force": force,
                "time": times, "asks": asks, "searches": searches,
                "covered": pre_covered}


# ==================== 5. 自检实验 ====================

def evaluate(controller: TeachPlaceController, env: PlacementEnv,
             n: int = 160, mode: str = "id", affect_label: str = "calm",
             latency: str = "LAN", seed: int = 11) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    aff = AffectProfile.get(affect_label)
    rows = []
    for _ in range(n):
        ctx = env.sample_context(mode)
        bias = mode_bias(mode, rng)
        rows.append(controller.run_episode(env, ctx, aff, latency, rng, bias))
    return {
        "success": float(np.mean([r["success"] for r in rows])),
        "unsafe": float(np.mean([r["unsafe_release"] for r in rows])),
        "released": float(np.mean([r["released"] for r in rows])),
        "err": float(np.mean([r["err"] for r in rows])),
        "time": float(np.mean([r["time"] for r in rows])),
        "asks": float(np.mean([r["asks"] for r in rows])),
        "searches": float(np.mean([r["searches"] for r in rows])),
        "covered": float(np.mean([r["covered"] for r in rows])),
    }


def mean_bc_predictor(demos: List[DemoChunk]) -> np.ndarray:
    arr = np.stack([d.action for d in demos if d.phase == "release"])
    return arr.mean(axis=0)


def run_baseline(env: PlacementEnv, demos: List[DemoChunk], spec: PlacementSpec,
                 n: int, mode: str, affect_label: str, latency: str,
                 seed: int = 11) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    aff = AffectProfile.get(affect_label)
    mean_action = mean_bc_predictor(demos)
    rows = []
    for _ in range(n):
        ctx = env.sample_context(mode)
        bias = mode_bias(mode, rng)
        truth = env.true_action(ctx, "release", bias)
        err_norm, force, stable = env.execute(mean_action, truth, spec, aff,
                                              latency, rng)
        ok = placement_predicate(err_norm, force, spec, stable)
        rows.append({"success": float(ok),
                     "unsafe": float(err_norm > 1.0 or force > spec.force_limit),
                     "err": err_norm, "time": 1.0 / aff.speed})
    return {"success": float(np.mean([r["success"] for r in rows])),
            "unsafe": float(np.mean([r["unsafe"] for r in rows])),
            "released": 1.0, "err": float(np.mean([r["err"] for r in rows])),
            "time": float(np.mean([r["time"] for r in rows])),
            "asks": 0.0, "searches": 0.0, "covered": 0.0}


def demo():
    print("=" * 74)
    print("[Demo 1] 示教事件序列 -> 放置相位块")
    events = ["reach_target", "align_done", "contact_ok", "seat_ok", "release_ok"]
    phases = event_automaton_segment(events)
    print(f"  events={events}")
    print(f"  phases={phases}  (approach -> align -> seat -> seat -> release)")

    print("=" * 74)
    print("[Demo 2] 示教检索 + 保形释放门 vs 基线（160 回合/档位）")
    env = PlacementEnv(seed=0)
    demos = env.make_demos(n=12, seed=1)
    spec_fragile = PlacementSpec("fragile_cup", tolerance_xy=0.008,
                                 tolerance_yaw=0.03, force_limit=10.0,
                                 fragile=True)
    ret = DemoRetriever(demos, phase_aware=True, k=3)
    q = ret.conformal_calibrate(env, spec_fragile, n_calib=80, alpha=0.10)
    print(f"  conformal q_hat={ {k: round(v, 3) for k, v in q.items()} }")

    ret_ablate = DemoRetriever(demos, phase_aware=False, k=3)

    methods = {
        "B1 BC-mean": None,
        "B2 retrieval-no-gate": TeachPlaceController(ret, spec_fragile,
                                                      use_gate=False),
        "B3 phase+gate-no-search": TeachPlaceController(ret, spec_fragile,
                                                         use_search=False,
                                                         use_ask=False),
        "B4 TeachPlace(full)": TeachPlaceController(ret, spec_fragile),
        "A1 no-phase": TeachPlaceController(ret_ablate, spec_fragile),
    }

    for domain, mode, affect, latency in [
        ("ID  calm/LAN", "id", "calm", "LAN"),
        ("ID  anxious/Congested", "id", "anxious", "Congested"),
        ("OOD calm/WiFi", "ood", "calm", "WiFi"),
        ("OOD anxious/Skew", "ood", "anxious", "Skew"),
    ]:
        print(f"\n  --- {domain} ---")
        print(f"  {'method':<26s} {'succ':>6s} {'unsafe':>7s} {'err':>6s} "
              f"{'time':>6s} {'asks':>6s} {'search':>7s} {'cov':>6s}")
        for name, ctrl in methods.items():
            if ctrl is None:
                m = run_baseline(env, demos, spec_fragile, 160, mode, affect,
                                 latency)
            else:
                m = evaluate(ctrl, env, 160, mode, affect, latency)
            print(f"  {name:<26s} {m['success']:6.3f} {m['unsafe']:7.3f} "
                  f"{m['err']:6.3f} {m['time']:6.2f} {m['asks']:6.2f} "
                  f"{m['searches']:7.2f} {m['covered']:6.3f}")

    print("=" * 74)
    print("[Demo 3] 少量人工修正示范 -> OOD 检索误差与门控成功率提升")
    gate_only = TeachPlaceController(ret, spec_fragile, use_search=False,
                                     use_ask=False)
    before = evaluate(gate_only, env, 160, "ood", "calm", "WiFi", seed=21)
    rng = np.random.default_rng(41)
    ctxs = [env.sample_context("ood") for _ in range(160)]
    biases = [mode_bias("ood", rng) for _ in ctxs]

    def raw_error() -> float:
        es = []
        for c, b in zip(ctxs, biases):
            pred, _ = ret.predict(c, "release")
            truth = env.true_action(c, "release", b)
            es.append(normalize_error(pred - truth, spec_fragile))
        return float(np.mean(es))

    raw_before = raw_error()
    for j in range(6):
        ctx = env.sample_context("ood")
        bias = np.array([0.012, -0.010, 0.020])
        truth = env.true_action(ctx, "release", bias)
        ret.demos.append(DemoChunk(100 + j, "release", ctx.copy(),
                                   truth + rng.normal(0, 0.001, 3),
                                   affect="calm", success=True))
    raw_after = raw_error()
    after = evaluate(gate_only, env, 160, "ood", "calm", "WiFi", seed=21)
    print(f"  修正前: raw_err={raw_before:.3f} gate_only_success={before['success']:.3f}")
    print(f"  修正后: raw_err={raw_after:.3f} gate_only_success={after['success']:.3f}")

    print("=" * 74)
    print("[Demo 4] 人像 × 延迟耦合（full TeachPlace，OOD）")
    for affect in ("calm", "anxious", "excited", "fatigued"):
        for latency in ("LAN", "Congested"):
            m = evaluate(TeachPlaceController(ret, spec_fragile), env, 80,
                         "ood", affect, latency, seed=31)
            print(f"  affect={affect:<9s} latency={latency:<9s} "
                  f"success={m['success']:.3f} unsafe={m['unsafe']:.3f} "
                  f"time={m['time']:.2f} asks={m['asks']:.2f}")
    print("=" * 74)


if __name__ == "__main__":
    demo()
