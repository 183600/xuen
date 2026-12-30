from __future__ import annotations
from dataclasses import dataclass, field, replace
from typing import Dict, List, Optional, Tuple, Callable, Any
from itertools import product
import numpy as np


# ==================== 1. 意图帧、组合式解析与信念 ====================

@dataclass(frozen=True)
class IntentFrame:
    """结构化意图帧：承袭事件自动机/块计划，但把意图显式化。"""
    verb: str                 # grasp / place / handoff / inspect
    obj: str                  # cup / bottle / block / box
    target: str = "any"       # table / shelf / tray / hand / any
    constraint: str = "normal"  # normal / fragile / gentle / fast

    def plan_signature(self) -> Tuple[str, ...]:
        base = ("approach", "grasp")
        if self.verb == "handoff":
            return base + ("carry", "handoff")
        if self.verb == "inspect":
            return ("approach", "inspect")
        if self.verb == "place":
            return base + ("carry", "place")
        return base


VERB_LEXICON = {
    "抓": "grasp", "拿": "grasp", "拾取": "grasp",
    "放": "place", "放置": "place",
    "递": "handoff", "交给": "handoff",
    "检查": "inspect", "查看": "inspect",
}
OBJECT_LEXICON = {"杯子": "cup", "瓶子": "bottle", "方块": "block", "盒子": "box"}
TARGET_LEXICON = {"桌上": "table", "架子": "shelf", "托盘": "tray", "人手里": "hand"}
AMBIGUOUS_TARGETS = {"那边": ("table", "shelf"), "那里": ("table", "tray")}
CONSTRAINT_LEXICON = {"易碎": "fragile", "小心": "gentle", "快": "fast"}


def parse_intents(utterance: str) -> List[IntentFrame]:
    """组合式意图解析：按槽位组合生成候选，不依赖整句记忆。

    「那边」类空间指代保留为多候选，交由信念/澄清模块消歧。
    """
    verb = next((v for w, v in VERB_LEXICON.items() if w in utterance), None)
    obj = next((o for w, o in OBJECT_LEXICON.items() if w in utterance), None)
    if verb is None or obj is None:
        return []
    target_words = {w: t for w, t in TARGET_LEXICON.items() if w in utterance}
    targets: List[str] = list(target_words.values())
    for w, ts in AMBIGUOUS_TARGETS.items():
        if w in utterance:
            targets.extend(ts)
    if not targets:
        targets = ["any"]
    targets = list(dict.fromkeys(targets))
    constraint = next((c for w, c in CONSTRAINT_LEXICON.items() if w in utterance), "normal")
    return [IntentFrame(verb, obj, t, constraint) for t in targets]


def _softmax(logits: np.ndarray) -> np.ndarray:
    z = logits - np.max(logits)
    e = np.exp(z)
    return e / np.sum(e)


@dataclass
class IntentBelief:
    frames: List[IntentFrame]
    probs: np.ndarray

    @classmethod
    def from_frames(cls, frames: List[IntentFrame], priors: Optional[List[float]] = None) -> "IntentBelief":
        if not frames:
            return cls([], np.zeros(0))
        p = np.ones(len(frames)) if priors is None else np.asarray(priors, dtype=float)
        p = p / p.sum()
        return cls(list(frames), p)

    def map(self) -> IntentFrame:
        return self.frames[int(np.argmax(self.probs))]

    def max_prob(self) -> float:
        return float(np.max(self.probs)) if len(self.probs) else 0.0

    def update(self, log_likelihoods: Dict[IntentFrame, float]) -> "IntentBelief":
        """贝叶斯更新：p(y|o) ∝ p(y)·exp(ll(y))。"""
        if not self.frames:
            return self
        ll = np.array([log_likelihoods.get(f, 0.0) for f in self.frames], dtype=float)
        logp = np.log(np.clip(self.probs, 1e-12, None)) + ll
        return IntentBelief(self.frames, _softmax(logp))


# ==================== 2. 共形意图集合（覆盖保证） ====================

class ConformalIntentSet:
    """分裂共形预测：以非一致性分数 s(y)=1-p(y) 构造意图集合 B，保证 P(y*∈B)≥1-α。"""

    def __init__(self, alpha: float = 0.1):
        self.alpha = alpha
        self.q: Optional[float] = None

    def calibrate(self, nonconformity: np.ndarray) -> float:
        n = len(nonconformity)
        k = int(np.ceil((n + 1) * (1.0 - self.alpha)))
        k = min(max(k, 1), n)
        self.q = float(np.sort(nonconformity)[k - 1])
        return self.q

    def set_for(self, belief: IntentBelief) -> List[IntentFrame]:
        assert self.q is not None, "先 calibrate"
        scores = 1.0 - belief.probs
        return [f for f, s in zip(belief.frames, scores) if s <= self.q + 1e-12]


def calibrate_conformal_on_slot_posteriors(
    rng: np.random.Generator, alpha: float = 0.1,
    n_cal: int = 1000, n_test: int = 3000,
) -> Tuple[ConformalIntentSet, Dict[str, float]]:
    """用槽位分布合成观测，校准并检验共形意图集合覆盖率与集合大小。"""

    def draw_obs_and_true(rd: np.random.Generator) -> Tuple[np.ndarray, int]:
        # 4 个二值槽位 → 16 个意图帧；先采样真值，再生成带噪槽位后验
        true_slots = [int(rd.integers(0, 2)) for _ in range(4)]
        dists = []
        for ts in true_slots:
            p_true = rd.uniform(0.40, 0.99)
            p = np.zeros(2)
            p[ts] = p_true
            p[1 - ts] = 1.0 - p_true
            dists.append(p)
        probs = np.einsum("a,b,c,d->abcd", *dists).ravel()
        true_flat = ((true_slots[0] * 2 + true_slots[1]) * 2 + true_slots[2]) * 2 + true_slots[3]
        return probs, true_flat

    rng_cal = np.random.default_rng(int(rng.integers(0, 1 << 31)))
    scores = []
    for _ in range(n_cal):
        probs, true_flat = draw_obs_and_true(rng_cal)
        scores.append(1.0 - probs[true_flat])
    conf = ConformalIntentSet(alpha)
    q = conf.calibrate(np.array(scores))

    rng_test = np.random.default_rng(int(rng.integers(0, 1 << 31)))
    covered, sizes = 0, []
    for _ in range(n_test):
        probs, true_flat = draw_obs_and_true(rng_test)
        # 与 set_for 相同规则：1-p_i <= q
        members = np.where(1.0 - probs <= q + 1e-12)[0]
        covered += int(true_flat in members)
        sizes.append(len(members))
    return conf, {
        "alpha": alpha,
        "q_threshold": round(q, 4),
        "coverage": round(covered / n_test, 4),
        "mean_set_size": round(float(np.mean(sizes)), 3),
        "p90_set_size": float(np.percentile(sizes, 90)),
    }


# ==================== 3. 延迟可行的意图澄清（VOI） ====================

@dataclass
class InteractionDecision:
    kind: str          # ACT / ASK / WAIT
    target: Optional[str] = None
    utility_gain: float = 0.0
    detail: str = ""


def decide_intent_action(
    belief: IntentBelief,
    latency: Dict[str, float],
    deadline_remaining: float,
    ask_cost: float = 0.25,
    exec_cost: float = 0.2,
    wrong_cost: float = 6.0,
    wait_cost: float = 1.0,
    human_latency: float = 0.8,
) -> InteractionDecision:
    """在意图信念上做 VOI 决策，同时检查 ASK 的延迟截止时间可行性。

    ASK 可行 ⇔ L_cmd + L_human^{p95} + L_obs ≤ deadline_remaining。
    """
    ask_feasible = (
        latency.get("cmd", 0.0) + human_latency + latency.get("obs", 0.0)
        <= deadline_remaining
    )
    targets = sorted({f.target for f in belief.frames})
    if not targets:
        return InteractionDecision("WAIT", detail="无候选意图")

    # ACT(t) 的期望代价：选对 0.2，选错 6.0
    def act_expected(t: str) -> float:
        p_t = float(sum(p for f, p in zip(belief.frames, belief.probs) if f.target == t))
        return exec_cost * p_t + wrong_cost * (1.0 - p_t)

    best_act_target, best_act_cost = min(
        ((t, act_expected(t)) for t in targets), key=lambda kv: kv[1]
    )
    ask_expected = ask_cost + exec_cost if ask_feasible else float("inf")

    if ask_feasible and ask_expected < best_act_cost and ask_expected < wait_cost:
        return InteractionDecision(
            "ASK", target=None, utility_gain=round(best_act_cost - ask_expected, 3),
            detail="VOI>0 且延迟可行：先澄清再执行",
        )
    if best_act_cost <= wait_cost:
        return InteractionDecision(
            "ACT", target=best_act_target,
            utility_gain=round(wait_cost - best_act_cost, 3),
            detail=f"信念足够集中：执行目标 {best_act_target}",
        )
    status = "ASK 超时不可行" if not ask_feasible else "ASK 期望代价高于等待"
    return InteractionDecision(
        "WAIT", target=best_act_target,
        utility_gain=round(wait_cost - best_act_cost, 3),
        detail=f"{status}：保守等待/保持安全态",
    )


# ==================== 4. 不变量门控的块编码器（OOD 泛化） ====================

def _make_env(seed: int, n: int, spurious_sign: float,
              mu: float = 1.0, noise: float = 0.8) -> Tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    y = rng.integers(0, 2, size=n)
    ys = 2 * y - 1
    x0 = mu * ys + noise * rng.standard_normal(n)   # 因果不变量
    x1 = mu * ys + noise * rng.standard_normal(n)   # 因果不变量
    x2 = 0.3 * ys + noise * rng.standard_normal(n)  # 弱因果
    s = spurious_sign * ys + 0.3 * rng.standard_normal(n)  # 环境相关伪相关特征
    X = np.column_stack([x0, x1, x2, s, np.ones(n)])
    return X, y


def _fit_logreg(X: np.ndarray, y: np.ndarray, l2: float = 0.01,
                lr: float = 0.5, iters: int = 2500) -> np.ndarray:
    w = np.zeros(X.shape[1])
    for _ in range(iters):
        z = np.clip(X @ w, -30, 30)
        p = 1.0 / (1.0 + np.exp(-z))
        g = X.T @ (p - y) / len(y) + l2 * w
        w -= lr * g
    return w


def _accuracy(w: np.ndarray, X: np.ndarray, y: np.ndarray) -> float:
    return float(np.mean((X @ w > 0) == y))


def run_ood_encoder_experiment(seed: int = 7) -> Dict[str, Any]:
    """训练 env0（伪相关+）与 env1（伪相关-），在 env2（伪相关反转）测 OOD。

    对比 ERM（用全部特征）与环境一致性不变量门控（IRMv1 的线性特征门控代理）。
    """
    X0, y0 = _make_env(seed, 1000, +0.95)
    X1, y1 = _make_env(seed + 1, 80, -0.95)
    Xo, yo = _make_env(seed + 2, 400, -0.95)
    Xt, yt = np.vstack([X0, X1]), np.concatenate([y0, y1])

    w_erm = _fit_logreg(Xt, yt)
    w0 = _fit_logreg(X0, y0)
    w1 = _fit_logreg(X1, y1)
    coefs = np.vstack([w0[:-1], w1[:-1]])
    mean_coef, std_coef = coefs.mean(0), coefs.std(0)
    inv_score = np.abs(mean_coef) / (std_coef + 0.15)
    mask = inv_score > 0.5
    if not mask.any():
        mask[np.argmax(inv_score)] = True

    cols = list(np.where(mask)[0]) + [Xt.shape[1] - 1]
    w_inv = np.zeros(Xt.shape[1])
    w_inv[cols] = _fit_logreg(Xt[:, cols], yt)

    return {
        "erm_train_env0_acc": round(_accuracy(w_erm, X0, y0), 4),
        "erm_train_env1_acc": round(_accuracy(w_erm, X1, y1), 4),
        "erm_ood_env2_acc": round(_accuracy(w_erm, Xo, yo), 4),
        "inv_train_env0_acc": round(_accuracy(w_inv, X0, y0), 4),
        "inv_train_env1_acc": round(_accuracy(w_inv, X1, y1), 4),
        "inv_ood_env2_acc": round(_accuracy(w_inv, Xo, yo), 4),
        "feature_invariance_scores": [round(float(s), 3) for s in inv_score],
        "selected_invariant_mask": [bool(b) for b in mask],
        "erm_weights": [round(float(v), 3) for v in w_erm],
        "inv_weights": [round(float(v), 3) for v in w_inv],
    }


# ==================== 5. 意图到块计划的编译与意图修复 ====================

@dataclass
class ChunkSpec:
    kind: str
    verify_key: str
    params: Dict[str, Any] = field(default_factory=dict)
    passed: bool = False


def compile_chunk_plan(frame: IntentFrame) -> List[ChunkSpec]:
    """把意图帧编译为带验证谓词的块序列；不同语句若落到同一意图则共享块结构。"""
    plan: List[ChunkSpec] = [
        ChunkSpec("approach", "target_in_reach", {"target": frame.target}),
        ChunkSpec("grasp", "grip_force_ok", {"obj": frame.obj, "constraint": frame.constraint}),
    ]
    if frame.verb == "handoff":
        plan += [ChunkSpec("carry", "handoff_position_ok", {"obj": frame.obj}),
                 ChunkSpec("handoff", "handoff_ok", {"obj": frame.obj})]
    elif frame.verb == "inspect":
        plan += [ChunkSpec("inspect", "inspection_ok", {"obj": frame.obj})]
    else:
        plan += [ChunkSpec("carry", "object_at_goal", {"target": frame.target}),
                 ChunkSpec("place", "pose_and_force_ok", {"target": frame.target})]
    return plan


class CIIEMBCController:
    """意图不变量块控制器：信念 → 澄清/执行 → 逐步验证 → 信念修复。"""

    def __init__(self, belief: IntentBelief, conformal: Optional[ConformalIntentSet] = None):
        self.belief = belief
        self.conformal = conformal
        self.plan: List[ChunkSpec] = []
        self.executed_chunk = 0
        self.rollbacks = 0
        self.replans = 0
        self.log: List[Dict[str, Any]] = []

    def ensure_plan(self) -> None:
        if not self.plan:
            self.plan = compile_chunk_plan(self.belief.map())

    def act(self, latencies: Dict[str, float], deadline: float) -> InteractionDecision:
        return decide_intent_action(self.belief, latencies, deadline)

    def _on_verification_failure(self, chunk: ChunkSpec, world: Dict[str, Any]) -> None:
        # 若 carry/place 的目标验证失败且存在替代目标假设，按观测更新意图信念
        if chunk.kind == "carry" and not world.get("object_at_goal", False):
            target_obs = world.get("observed_location")
            ll = {}
            for f in self.belief.frames:
                if target_obs is None:
                    ll[f] = -0.5
                else:
                    ll[f] = 2.0 if f.target == target_obs else -3.0
            self.belief = self.belief.update(ll)
            self.rollbacks += 1
            self.replans += 1
            self.plan = compile_chunk_plan(self.belief.map())
            self.executed_chunk = 0

    def execute(self, chunk_worlds: List[Dict[str, Any]]) -> Dict[str, Any]:
        self.ensure_plan()
        idx = 0
        for world in chunk_worlds:
            if idx >= len(self.plan):
                break
            chunk = self.plan[idx]
            ok = bool(world.get(chunk.verify_key, False))
            entry = {
                "chunk": chunk.kind,
                "intent_target": self.belief.map().target,
                "verified": ok,
                "passed": ok,
            }
            self.log.append(entry)
            if ok:
                chunk.passed = True
                idx += 1
                self.executed_chunk = idx
            else:
                self._on_verification_failure(chunk, world)
                if self.replans and len(self.log) > 12:
                    break
                idx = self.executed_chunk
        success = all(c.passed for c in self.plan) and len(self.plan) > 0
        return {
            "success": success,
            "final_intent": self.belief.map(),
            "rollbacks": self.rollbacks,
            "replans": self.replans,
            "log": self.log,
            "n_plan": len(self.plan),
        }


# ==================== 6. 合成演示与自检 ====================

def _compositional_parser_experiment() -> Dict[str, float]:
    """训练模板覆盖不到的组合，测试组合式解析 vs 整句记忆基线。"""
    train_combos = {
        ("抓", "杯子", "桌上"), ("放", "杯子", "桌上"), ("抓", "瓶子", "架子"),
        ("放", "瓶子", "架子"), ("递", "方块", "人手里"), ("抓", "方块", "托盘"),
        ("放", "盒子", "桌上"), ("递", "杯子", "人手里"),
    }
    all_combos = [
        (v, o, t)
        for v in ("抓", "放", "递")
        for o in ("杯子", "瓶子", "方块")
        for t in ("桌上", "架子", "托盘")
    ]
    test_combos = [c for c in all_combos if c not in train_combos]
    # 记忆基线：取词袋重叠最大的训练句模板
    train_items = [(f"{v}{o}放到{t}", (v, o, t)) for v, o, t in train_combos]

    def memory_baseline(utt: str) -> Optional[IntentFrame]:
        toks = set(utt)
        best = max(train_items, key=lambda it: len(toks & set(it[0])))
        v, o, t = best[1]
        vmap = {"抓": "grasp", "放": "place", "递": "handoff"}
        omap = {"杯子": "cup", "瓶子": "bottle", "方块": "block", "盒子": "box"}
        tmap = {"桌上": "table", "架子": "shelf", "托盘": "tray", "人手里": "hand"}
        frames = parse_intents(f"{v}{o}{t}")
        return frames[0] if frames else IntentFrame(vmap[v], omap[o], tmap[t])

    comp_ok, mem_ok = 0, 0
    for v, o, t in test_combos:
        utt = f"{v}{o}放到{t}" if v != "递" else f"把{o}递到{t}"
        frames = parse_intents(utt)
        gold = IntentFrame(
            {"抓": "grasp", "放": "place", "递": "handoff"}[v],
            {"杯子": "cup", "瓶子": "bottle", "方块": "block", "盒子": "box"}[o],
            {"桌上": "table", "架子": "shelf", "托盘": "tray", "人手里": "hand"}[t],
        )
        if gold in frames:
            comp_ok += 1
        if memory_baseline(utt) == gold:
            mem_ok += 1
    n = len(test_combos)
    return {
        "n_unseen_combos": n,
        "compositional_acc": round(comp_ok / n, 4),
        "memory_baseline_acc": round(mem_ok / n, 4),
    }


def demo() -> None:
    print("=" * 72)
    print("[Demo 1] 组合式意图解析：未见过槽位组合的 OOD 泛化")
    stats = _compositional_parser_experiment()
    print(f"  未见组合数={stats['n_unseen_combos']} "
          f"组合式解析={stats['compositional_acc']:.3f} "
          f"整句记忆基线={stats['memory_baseline_acc']:.3f}")

    print("=" * 72)
    print("[Demo 2] 共形意图集合：覆盖率与自适应集合大小")
    rng = np.random.default_rng(0)
    conf, cstats = calibrate_conformal_on_slot_posteriors(rng, alpha=0.1)
    print(f"  alpha={cstats['alpha']} q={cstats['q_threshold']} "
          f"实测覆盖={cstats['coverage']} 平均集合大小={cstats['mean_set_size']} "
          f"p90集合大小={cstats['p90_set_size']}")

    print("=" * 72)
    print("[Demo 3] 延迟可行 VOI 澄清：同一歧义在 LAN 下 ASK，Congested 下 WAIT")
    frames = parse_intents("把杯子放到那边")
    belief = IntentBelief.from_frames(frames, [0.55, 0.45])
    for name, lat, dl in [
        ("LAN", {"cmd": 0.02, "obs": 0.02}, 2.0),
        ("WiFi", {"cmd": 0.12, "obs": 0.12}, 1.5),
        ("Congested", {"cmd": 0.80, "obs": 0.80}, 1.5),
    ]:
        d = decide_intent_action(belief, lat, dl)
        print(f"  {name:10s} -> {d.kind:4s} target={d.target} gain={d.utility_gain} ({d.detail})")

    print("=" * 72)
    print("[Demo 4] 不变量块编码器：多环境伪相关下的 OOD 泛化")
    res = run_ood_encoder_experiment()
    print(f"  ERM  OOD(env2) acc={res['erm_ood_env2_acc']:.3f}  weights={res['erm_weights']}")
    print(f"  INV  OOD(env2) acc={res['inv_ood_env2_acc']:.3f}  weights={res['inv_weights']}")
    print(f"  不变量分数={res['feature_invariance_scores']} mask={res['selected_invariant_mask']}")

    print("=" * 72)
    print("[Demo 5] 块验证驱动的意图修复：错误目标 -> 更新信念 -> 局部重规划")
    frames = parse_intents("把杯子放到那边")
    belief = IntentBelief.from_frames(frames, [0.8, 0.2])
    ctrl = CIIEMBCController(belief, conf)
    # 初始执行: approach, grasp 成功；carry 到 table 验证失败并观测到 shelf；随后重规划
    worlds = [
        {"target_in_reach": True},
        {"grip_force_ok": True},
        {"object_at_goal": False, "observed_location": "shelf"},
        {"target_in_reach": True},
        {"grip_force_ok": True},
        {"object_at_goal": True},
        {"pose_and_force_ok": True},
    ]
    out = ctrl.execute(worlds)
    print(f"  success={out['success']} final_target={out['final_intent'].target} "
          f"rollbacks={out['rollbacks']} replans={out['replans']} "
          f"final_belief={dict(zip([f.target for f in ctrl.belief.frames], np.round(ctrl.belief.probs, 3)))}")
    print("=" * 72)


if __name__ == "__main__":
    demo()
