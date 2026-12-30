from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any, Set, Callable
import copy
import numpy as np


# ==================== 数据结构 ====================

@dataclass
class Demonstration:
    """一次人类示教：指令 + 事件序列 + (状态, 动作) 轨迹。"""
    demo_id: int
    instruction: str
    events: List[str]
    states: np.ndarray            # (T, d_s)
    actions: np.ndarray           # (T, d_a)
    slots: Dict[str, str] = field(default_factory=dict)


@dataclass
class SkillDemo:
    """示教切分后得到的块级技能片段。"""
    chunk_type: str
    states: np.ndarray
    actions: np.ndarray
    post_event: str
    slots: Dict[str, str] = field(default_factory=dict)


@dataclass
class SkillModel:
    """从示教片段学到的块级线性策略 + 覆盖度估计。"""
    chunk_type: str
    W: np.ndarray                 # (d_a, d_s)
    b: np.ndarray                 # (d_a,)
    sigma: float                  # 残差不确定度
    support: np.ndarray           # 示教状态均值
    n_samples: int = 0
    demo_states: np.ndarray = field(default_factory=lambda: np.zeros((0, 0)))
    demo_targets: np.ndarray = field(default_factory=lambda: np.zeros((0, 0)))
    bandwidth: float = 1.0

    def predict(self, state: np.ndarray) -> np.ndarray:
        return self.W @ state + self.b

    def coverage(self, state: np.ndarray) -> float:
        """示教覆盖度：对最近示教状态的 RBF 核响应 ∈ [0,1]。"""
        if len(self.demo_states) == 0:
            return 0.0
        dists = np.linalg.norm(self.demo_states - state[None, :], axis=1)
        d_min = float(np.min(dists))
        return float(np.exp(-0.5 * (d_min / max(self.bandwidth, 1e-3)) ** 2))

    def residual_uncertainty(self, state: np.ndarray) -> float:
        return self.sigma * (1.0 + 0.5 * (1.0 - self.coverage(state)))


@dataclass
class DialogueBelief:
    """对话信念状态：槽位分布 + 任务风险 + 延迟/人像状态。"""
    slots: Dict[str, Dict[str, float]] = field(default_factory=dict)
    risk: float = 0.2
    affect: str = "calm"
    latency: float = 0.02
    deadline: float = 1.0
    turns: int = 0

    def entropy(self, slot: str) -> float:
        p = np.array(list(self.slots.get(slot, {}).values()))
        p = p[p > 0]
        if len(p) <= 1:
            return 0.0
        return float(-(p * np.log(p)).sum())

    def max_slot(self, slot: str) -> Tuple[Optional[str], float]:
        dist = self.slots.get(slot, {})
        if not dist:
            return None, 0.0
        k = max(dist, key=dist.get)
        return k, float(dist[k])


@dataclass
class DialogueAction:
    kind: str                     # ACT / ASK_SLOT / CONFIRM / REQUEST_DEMO / WAIT
    slot: Optional[str] = None
    utility: float = 0.0
    query: Optional[str] = None


# ==================== 1. 示教切分：事件对齐 + 块级技能提取 ====================

class DemoChunkExtractor:
    """把示教轨迹按事件里程碑切分为块，并验证切分与事件一致。"""

    def __init__(self, event_to_chunk: Dict[str, str],
                 milestone_events: Set[str]):
        self.event_to_chunk = event_to_chunk
        self.milestone_events = milestone_events

    def segment(self, demo: Demonstration) -> List[SkillDemo]:
        T = len(demo.states)
        E = len(demo.events)
        if T == 0 or E == 0:
            return []
        # 将事件均匀/按比例对齐到轨迹时间轴（也可用真实事件时间戳）
        event_pos = [int(round((i + 1) * T / (E + 1))) for i in range(E)]
        event_pos[-1] = T
        segments: List[SkillDemo] = []
        start = 0
        for ev, pos in zip(demo.events, event_pos):
            if ev in self.milestone_events:
                pos = max(start + 1, min(pos, T))
                ctype = self.event_to_chunk.get(ev, "unknown")
                segments.append(SkillDemo(
                    chunk_type=ctype,
                    states=demo.states[start:pos].copy(),
                    actions=demo.actions[start:pos].copy(),
                    post_event=ev,
                    slots=dict(demo.slots),
                ))
                start = pos
        if start < T:
            ctype = self.event_to_chunk.get(
                demo.events[-1], "approach") if demo.events else "approach"
            segments.append(SkillDemo(
                chunk_type=ctype,
                states=demo.states[start:].copy(),
                actions=demo.actions[start:].copy(),
                post_event=demo.events[-1] if demo.events else "",
                slots=dict(demo.slots),
            ))
        return segments


class SkillLibrary:
    """示教技能库：按块类型拟合线性策略并维护示教覆盖度。"""

    def __init__(self, state_dim: int, action_dim: int):
        self.state_dim = state_dim
        self.action_dim = action_dim
        self.models: Dict[str, SkillModel] = {}

    @staticmethod
    def _fit_linear(X: np.ndarray, Y: np.ndarray) -> Tuple[np.ndarray, np.ndarray, float]:
        Xa = np.hstack([X, np.ones((len(X), 1))])
        coef, *_ = np.linalg.lstsq(Xa, Y, rcond=None)
        W = coef[:X.shape[1]].T
        b = coef[X.shape[1]]
        resid = Y - (X @ W.T + b)
        sigma = float(np.sqrt(np.mean(resid ** 2))) if len(X) else 1.0
        return W, b, max(sigma, 1e-3)

    def add_skill_demos(self, skill_demos: List[SkillDemo]) -> None:
        groups: Dict[str, List[SkillDemo]] = {}
        for sd in skill_demos:
            groups.setdefault(sd.chunk_type, []).append(sd)
        for ctype, sds in groups.items():
            X = np.vstack([s.states for s in sds])
            Y = np.vstack([s.actions for s in sds])
            old = self.models.get(ctype)
            if old is not None and len(old.demo_states) > 0:
                X = np.vstack([old.demo_states, X])
                Y = np.vstack([old.demo_targets, Y])
            W, b, sigma = self._fit_linear(X, Y)
            # 覆盖度带宽取最近邻距离中位数（示教分布尺度）
            sub = X if len(X) <= 200 else X[np.random.default_rng(0).choice(len(X), 200, replace=False)]
            dmat = np.linalg.norm(sub[:, None, :] - sub[None, :, :], axis=2)
            dmat[dmat == 0] = np.inf
            nn = dmat.min(axis=1)
            bandwidth = float(np.median(nn)) if np.isfinite(nn).any() else 1.0
            self.models[ctype] = SkillModel(
                chunk_type=ctype, W=W, b=b, sigma=sigma,
                support=X.mean(axis=0), n_samples=len(X),
                demo_states=X.copy(), demo_targets=Y.copy(),
                bandwidth=max(bandwidth, 1e-3),
            )

    def get(self, chunk_type: str) -> Optional[SkillModel]:
        return self.models.get(chunk_type)

    def coverage(self, chunk_type: str, state: np.ndarray) -> float:
        m = self.models.get(chunk_type)
        return 0.0 if m is None else m.coverage(state)

    def predict(self, chunk_type: str, state: np.ndarray) -> Optional[np.ndarray]:
        m = self.models.get(chunk_type)
        return None if m is None else m.predict(state)

    def coverage_report(self, chunk_types: List[str], states: List[np.ndarray]) -> Dict[str, float]:
        out: Dict[str, float] = {}
        for ctype in chunk_types:
            vals = [self.coverage(ctype, s) for s in states]
            out[ctype] = float(np.mean(vals)) if vals else 0.0
        return out


# ==================== 2. 指令解析与对话信念 ====================

SLOT_CANDIDATES = {
    "object": ["cup", "bottle", "box"],
    "destination": ["table", "shelf", "left", "right"],
}


def parse_instruction(instruction: str) -> DialogueBelief:
    """把自然语言指令解析成槽位信念；未提及/指代词 -> 均匀分布。"""
    text = instruction.lower()
    slots: Dict[str, Dict[str, float]] = {}
    for slot, cands in SLOT_CANDIDATES.items():
        if any(c in text for c in cands):
            present = [c for c in cands if c in text]
            if len(present) == 1:
                slots[slot] = {present[0]: 1.0}
            else:
                # 多个候选并存（如“左边或右边”）→ 不确定
                slots[slot] = {c: 1.0 / len(present) for c in present}
        else:
            # 指代词/缺失槽位 -> 均匀不确定
            slots[slot] = {c: 1.0 / len(cands) for c in cands}
    return DialogueBelief(slots=slots)


def update_belief(belief: DialogueBelief, slot: str, answer: str,
                  p_correct: float = 0.9) -> None:
    """用户回答后更新槽位信念（带噪声的观测更新）。"""
    cands = SLOT_CANDIDATES.get(slot, [answer])
    new_dist: Dict[str, float] = {}
    for c in cands:
        prior = belief.slots.get(slot, {}).get(c, 1.0 / len(cands))
        like = p_correct if c == answer else (1.0 - p_correct) / max(1, len(cands) - 1)
        new_dist[c] = prior * like
    z = sum(new_dist.values()) or 1.0
    belief.slots[slot] = {k: v / z for k, v in new_dist.items()}
    belief.turns += 1


# ==================== 3. 对话管理器：信念约束下的 POMDP 一步前瞻 ====================

class DialogueManager:
    """在 ACT / ASK_SLOT / CONFIRM / REQUEST_DEMO / WAIT 间做约束决策。

    关键点：提问成本随人像与延迟膨胀，且对话往返必须在块 deadline 内完成；
    覆盖率低时优先 REQUEST_DEMO 而非盲执行。
    """

    def __init__(self, ask_cost: float = 0.10, confirm_cost: float = 0.14,
                 demo_cost: float = 0.45, turn_latency: float = 0.12,
                 coverage_thresh: float = 0.20):
        self.ask_cost = ask_cost
        self.confirm_cost = confirm_cost
        self.demo_cost = demo_cost
        self.turn_latency = turn_latency
        self.coverage_thresh = coverage_thresh
        self.affect_mult = {"calm": 1.0, "anxious": 1.25, "excited": 0.8, "fatigued": 1.1}

    def _turn_feasible(self, belief: DialogueBelief) -> bool:
        return (belief.turns + 1) * self.turn_latency <= belief.deadline

    def decide(self, belief: DialogueBelief, coverage: float,
               chunk_type: str) -> DialogueAction:
        mult = self.affect_mult.get(belief.affect, 1.0)
        latency_pen = 1.0 + 1.0 * belief.latency
        candidates: List[DialogueAction] = []

        # ACT：以当前最大后验槽位执行
        p_obj, p_dst = belief.max_slot("object")[1], belief.max_slot("destination")[1]
        act_success = coverage * p_obj * p_dst * (1.0 - 0.35 * belief.risk)
        candidates.append(DialogueAction(
            "ACT", utility=act_success - 0.05 * belief.risk))

        # ASK_SLOT：逐槽位提问，收益为消除该槽位不确定度
        if self._turn_feasible(belief):
            for slot in ("object", "destination"):
                H = belief.entropy(slot)
                if H > 0.05:
                    gain = 0.55 * coverage * H * (1.0 - 0.3 * belief.risk)
                    cost = self.ask_cost * mult * latency_pen
                    candidates.append(DialogueAction(
                        "ASK_SLOT", slot=slot, utility=gain - cost,
                        query=f"请问目标{slot}是？"))

            # CONFIRM：高风险时确认计划
            if belief.risk > 0.35:
                gain = 0.35 * belief.risk * coverage
                cost = self.confirm_cost * mult * latency_pen
                candidates.append(DialogueAction(
                    "CONFIRM", utility=gain - cost,
                    query="我理解的目标是？请确认计划。"))

            # REQUEST_DEMO：覆盖度不足时请求纠正示教
            if coverage < self.coverage_thresh:
                gain = 0.9 * (1.0 - coverage)
                cost = self.demo_cost * mult
                candidates.append(DialogueAction(
                    "REQUEST_DEMO", utility=gain - cost,
                    query=f"我不熟悉{chunk_type}场景，能示范一次吗？"))

        # WAIT：保底
        candidates.append(DialogueAction("WAIT", utility=0.02))

        best = max(candidates, key=lambda a: a.utility)
        if best.kind == "WAIT" and coverage < self.coverage_thresh:
            best = DialogueAction("WAIT", utility=best.utility,
                                  query="保持安全等待，等待人工接管")
        return best


# ==================== 4. 集成控制器 ====================

class LfDDMController:
    """示教学习 + 对话管理 + 块级执行与验证回滚。"""

    def __init__(self, library: SkillLibrary, dialogue: DialogueManager,
                 event_to_chunk: Dict[str, str], verify_map: Dict[str, str]):
        self.library = library
        self.dialogue = dialogue
        self.event_to_chunk = event_to_chunk
        self.verify_map = verify_map
        self.interaction_log: List[Dict[str, Any]] = []

    def plan(self, instruction: str) -> Tuple[DialogueBelief, List[str]]:
        belief = parse_instruction(instruction)
        chunk_seq = ["approach", "grasp", "carry", "place"]
        return belief, chunk_seq

    def run_task(self, instruction: str, world: Dict[str, Any],
                 user_answers: Dict[str, str],
                 allow_dialogue: bool = True,
                 allow_ask: bool = True,
                 allow_demo: bool = True) -> Dict[str, Any]:
        belief, chunk_seq = self.plan(instruction)
        belief.risk = float(world.get("risk", 0.2))
        belief.affect = world.get("affect", "calm")
        belief.latency = float(world.get("latency", 0.02))
        belief.deadline = float(world.get("deadline", 1.0))
        executed: List[Dict[str, Any]] = []
        demo_requests = 0
        unsafe_attempts = 0
        asks = 0

        for ctype in chunk_seq:
            state = np.asarray(world["state"], dtype=float)
            cov = self.library.coverage(ctype, state)
            demo_provided = False
            action = DialogueAction("ACT", utility=0.0)
            if allow_dialogue:
                for _ in range(4):
                    action = self.dialogue.decide(belief, cov, ctype)
                    if action.kind == "ASK_SLOT" and action.slot is not None:
                        if not allow_ask:
                            action = DialogueAction("ACT", utility=0.0)
                            break
                        asks += 1
                        ans = user_answers.get(action.slot, SLOT_CANDIDATES[action.slot][0])
                        update_belief(belief, action.slot, ans)
                        continue
                    if action.kind == "CONFIRM":
                        if not allow_ask:
                            action = DialogueAction("ACT", utility=0.0)
                            break
                        asks += 1
                        belief.risk *= 0.6
                        continue
                    if action.kind == "REQUEST_DEMO":
                        if allow_demo and not demo_provided:
                            demo_requests += 1
                            demo_provided = True
                            self.library.add_skill_demos([SkillDemo(
                                ctype, state[None, :],
                                self.library.predict(ctype, state)[None, :]
                                if self.library.predict(ctype, state) is not None
                                else np.zeros((1, self.library.action_dim)),
                                "demo")])
                            cov = self.library.coverage(ctype, state)
                        continue
                    break
                    # WAIT/ACT 结束对话决策

            if action.kind == "WAIT":
                executed.append({"chunk": ctype, "ok": False, "reason": "wait"})
                continue

            obj = belief.max_slot("object")[0]
            dst = belief.max_slot("destination")[0]
            slot_ok = (obj == world["true_object"] and dst == world["true_destination"])
            base_ok = bool(world.get("base_success", {}).get(ctype, True))
            pred = self.library.predict(ctype, state)
            covered = cov >= self.dialogue.coverage_thresh or demo_provided
            ood = (not world.get("in_distribution", {}).get(ctype, True))
            pred_ok = pred is not None and (covered or (not ood and allow_dialogue is False and False))
            if not slot_ok:
                unsafe_attempts += 1
            if not covered:
                unsafe_attempts += 1
            ok = bool(slot_ok and base_ok and covered and pred is not None)
            executed.append({
                "chunk": ctype, "ok": ok, "coverage": round(cov, 3),
                "slot_ok": slot_ok, "ood": ood, "action": action.kind,
            })

        n_ok = sum(1 for e in executed if e["ok"])
        success = n_ok == len(chunk_seq)
        result = {
            "instruction": instruction,
            "success": success,
            "success_rate": round(n_ok / max(1, len(chunk_seq)), 3),
            "dialogue_turns": belief.turns,
            "asks": asks,
            "demo_requests": demo_requests,
            "unsafe_attempts": unsafe_attempts,
            "executed": executed,
        }
        self.interaction_log.append(result)
        return result


# ==================== 5. 合成数据、自检与对照实验 ====================

CHUNK_TYPES = ["approach", "grasp", "carry", "place"]
EVENTS = ["reach_target", "grasp_success", "carry_complete", "place_ok"]
EVENT_TO_CHUNK = dict(zip(EVENTS, CHUNK_TYPES))


def _true_slot_linear(chunk_type: str, x: np.ndarray) -> np.ndarray:
    """合成专家策略：不同块类型使用不同的线性映射。"""
    idx = CHUNK_TYPES.index(chunk_type) if chunk_type in CHUNK_TYPES else 0
    W = np.array([[0.8 + 0.1 * idx, -0.3, 0.2 * idx],
                  [0.2, 0.6 - 0.05 * idx, 0.1]])
    return W @ x


def make_demos(n: int = 80, seed: int = 0) -> List[Demonstration]:
    rng = np.random.default_rng(seed)
    demos: List[Demonstration] = []
    for d in range(n):
        states = rng.normal(0, 1, size=(16, 3))
        actions = np.vstack([_true_slot_linear(CHUNK_TYPES[min(i // 4, 3)], states[i])
                             + rng.normal(0, 0.02, 2) for i in range(16)])
        obj = rng.choice(SLOT_CANDIDATES["object"])
        dst = rng.choice(SLOT_CANDIDATES["destination"])
        inst = f"把{obj}放到{dst}"
        demos.append(Demonstration(d, inst, list(EVENTS), states, actions,
                                   {"object": obj, "destination": dst}))
    return demos


def build_library(demos: List[Demonstration]) -> Tuple[SkillLibrary, float]:
    extractor = DemoChunkExtractor(EVENT_TO_CHUNK, set(EVENTS))
    all_segments: List[SkillDemo] = []
    correct_events = 0
    total_events = 0
    for demo in demos:
        segs = extractor.segment(demo)
        all_segments.extend(segs)
        total_events += len(demo.events)
        correct_events += sum(1 for s in segs if s.post_event in EVENTS)
    lib = SkillLibrary(state_dim=3, action_dim=2)
    lib.add_skill_demos(all_segments)
    seg_acc = correct_events / max(1, total_events)
    return lib, seg_acc


def make_eval_worlds(n: int = 60, seed: int = 123) -> List[Dict[str, Any]]:
    rng = np.random.default_rng(seed)
    worlds = []
    ambiguous_flags = [i % 4 == 0 for i in range(n)]
    ood_flags = [i % 5 == 0 for i in range(n)]
    rng.shuffle(ambiguous_flags)
    rng.shuffle(ood_flags)
    for i in range(n):
        ambiguous = ambiguous_flags[i]
        ood = ood_flags[i]
        risky = bool(rng.random() < 0.33)
        obj = str(rng.choice(SLOT_CANDIDATES["object"]))
        dst = str(rng.choice(SLOT_CANDIDATES["destination"]))
        if ambiguous:
            instruction = "把它放到那里"   # 两个槽位都缺失
        else:
            instruction = f"把{obj}放到{dst}"
        state_ood = rng.normal(3.5, 0.3, 3) if ood else rng.normal(0, 1, 3)
        worlds.append({
            "instruction": instruction,
            "true_object": obj,
            "true_destination": dst,
            "risk": 0.6 if risky else 0.2,
            "affect": "calm" if rng.random() < 0.5 else "anxious",
            "latency": 0.02 if rng.random() < 0.5 else 0.6,
            "deadline": 1.2,
            "state": state_ood,
            "in_distribution": {c: not ood for c in CHUNK_TYPES},
            "base_success": {c: True for c in CHUNK_TYPES},
            "user_answers": {"object": obj, "destination": dst},
        })
    return worlds


def evaluate(policy: str, lib: SkillLibrary, worlds: List[Dict[str, Any]],
             dialogue: DialogueManager) -> Dict[str, Any]:
    ctrl = LfDDMController(copy.deepcopy(lib), dialogue, EVENT_TO_CHUNK,
                           {"place": "pose_and_force_ok"})
    results = []
    for w in worlds:
        if policy == "fixed_ask":
            res = _run_fixed_ask(ctrl, w, w["user_answers"])
        elif policy == "coverage_only":
            res = ctrl.run_task(w["instruction"], w, w["user_answers"],
                                allow_dialogue=True, allow_ask=False,
                                allow_demo=True)
        elif policy == "full":
            res = ctrl.run_task(w["instruction"], w, w["user_answers"],
                                allow_dialogue=True, allow_ask=True,
                                allow_demo=True)
        else:
            res = ctrl.run_task(w["instruction"], w, w["user_answers"],
                                allow_dialogue=False, allow_ask=False,
                                allow_demo=False)
        results.append(res)
    n = len(results)
    return {
        "policy": policy,
        "success_rate": round(sum(r["success"] for r in results) / n, 3),
        "avg_turns": round(sum(r["dialogue_turns"] for r in results) / n, 3),
        "avg_asks": round(sum(r["asks"] for r in results) / n, 3),
        "avg_demo_requests": round(sum(r["demo_requests"] for r in results) / n, 3),
        "avg_unsafe_attempts": round(sum(r["unsafe_attempts"] for r in results) / n, 3),
    }


def _run_fixed_ask(ctrl: LfDDMController, world: Dict[str, Any],
                   answers: Dict[str, str]) -> Dict[str, Any]:
    """基线：固定先问一个槽位，无覆盖度门控、无按需提问。"""
    belief, chunk_seq = ctrl.plan(world["instruction"])
    belief.risk = float(world.get("risk", 0.2))
    belief.affect = world.get("affect", "calm")
    belief.latency = float(world.get("latency", 0.02))
    belief.deadline = float(world.get("deadline", 1.0))
    update_belief(belief, "object", answers.get("object", "cup"))
    update_belief(belief, "destination", answers.get("destination", "table"))
    executed, unsafe = [], 0
    for ctype in chunk_seq:
        state = np.asarray(world["state"], dtype=float)
        obj = belief.max_slot("object")[0]
        dst = belief.max_slot("destination")[0]
        slot_ok = (obj == world.get("true_object", obj)
                   and dst == world.get("true_destination", dst))
        ood = not world.get("in_distribution", {}).get(ctype, True)
        if not slot_ok or ood:
            unsafe += 1
        ok = slot_ok and not ood and bool(world.get("base_success", {}).get(ctype, True))
        executed.append({"chunk": ctype, "ok": ok})
    n_ok = sum(1 for e in executed if e["ok"])
    return {
        "success": n_ok == len(chunk_seq),
        "success_rate": round(n_ok / len(chunk_seq), 3),
        "dialogue_turns": belief.turns, "asks": belief.turns,
        "demo_requests": 0, "unsafe_attempts": unsafe, "executed": executed,
    }


def self_check() -> None:
    print("=" * 72)
    print("[Self-check 1] 示教切分与技能库")
    demos = make_demos(80, seed=0)
    lib, seg_acc = build_library(demos)
    print(f"  demos={len(demos)} 切分事件一致率={seg_acc:.3f} "
          f"学到的技能={sorted(lib.models)}")
    for c in CHUNK_TYPES:
        m = lib.models[c]
        print(f"    {c:8s} n={m.n_samples:3d} sigma={m.sigma:.3f} "
              f"W[0,0]={m.W[0,0]:.3f}")
    print()

    print("=" * 72)
    print("[Self-check 2] 覆盖度门控（OOD 状态 → 覆盖度下降）")
    rng = np.random.default_rng(7)
    in_dist = [rng.normal(0, 1, 3) for _ in range(20)]
    ood = [rng.normal(3.5, 0.3, 3) for _ in range(20)]
    cov_in = lib.coverage_report(CHUNK_TYPES, in_dist + in_dist + in_dist)
    cov_ood = lib.coverage_report(CHUNK_TYPES, ood + ood + ood)
    for c in CHUNK_TYPES:
        print(f"    {c:8s} in_dist={cov_in[c]:.3f} ood={cov_ood[c]:.3f}")
    print()

    print("=" * 72)
    print("[Self-check 3] 对话管理器：不确定/低覆盖时提问，清晰时直接执行")
    dm = DialogueManager()
    b_clear = parse_instruction("把cup放到table")
    b_amb = parse_instruction("把它放到那里")
    a1 = dm.decide(b_clear, coverage=0.95, chunk_type="grasp")
    a2 = dm.decide(b_amb, coverage=0.95, chunk_type="grasp")
    a3 = dm.decide(b_clear, coverage=0.15, chunk_type="grasp")
    print(f"  clear+covered  -> {a1.kind}")
    print(f"  ambiguous      -> {a2.kind}({a2.slot})")
    print(f"  clear+low_cov  -> {a3.kind}")
    print()

    print("=" * 72)
    print("[Self-check 4] 交互式纠正示教：失败后请求示教并更新技能库")
    before = lib.models["grasp"].n_samples
    lib.add_skill_demos([SkillDemo(
        "grasp",
        np.random.default_rng(1).normal(3.5, 0.3, (8, 3)),
        np.vstack([_true_slot_linear("grasp", np.random.default_rng(1).normal(3.5, 0.3, 3))
                   for _ in range(8)]),
        "grasp_success")])
    after = lib.models["grasp"].n_samples
    print(f"  grasp samples {before} -> {after}; "
          f"OOD coverage -> {lib.coverage('grasp', np.array([3.5, 3.5, 3.5])):.3f}")
    print()


def run_experiments() -> None:
    demos = make_demos(80, seed=0)
    lib, _ = build_library(demos)
    worlds = make_eval_worlds(60, seed=123)
    dm = DialogueManager()
    print("=" * 72)
    print("[Comparative experiment] 60 个任务：25% 指代歧义 + 20% OOD 状态")
    print(f"{'policy':<16s} {'succ':>7s} {'turns':>7s} {'asks':>7s} "
          f"{'demos':>7s} {'unsafe':>7s}")
    rows = []
    for policy in ("bc_no_dialogue", "fixed_ask", "coverage_only", "full"):
        r = evaluate(policy, lib, worlds, dm)
        rows.append(r)
        print(f"{policy:<16s} {r['success_rate']:7.3f} {r['avg_turns']:7.3f} "
              f"{r['avg_asks']:7.3f} {r['avg_demo_requests']:7.3f} "
              f"{r['avg_unsafe_attempts']:7.3f}")
    print()
    print("  full vs bc_no_dialogue: "
          f"success {rows[3]['success_rate'] - rows[0]['success_rate']:+.3f}, "
          f"unsafe {rows[3]['avg_unsafe_attempts'] - rows[0]['avg_unsafe_attempts']:+.3f}")
    print("  full vs fixed_ask: "
          f"turns {rows[3]['avg_turns'] - rows[1]['avg_turns']:+.3f}")
    print("=" * 72)


if __name__ == "__main__":
    self_check()
    run_experiments()
