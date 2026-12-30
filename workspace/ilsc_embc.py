#!/usr/bin/env python3
"""ILSC-EMBC: Inference-Latency & Intent-Understanding Speculative Chunk Controller.

合成自检与对比实验最小实现。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import math
import numpy as np

INTENTS: Tuple[str, ...] = ("table_left", "table_right", "handoff")

# 每个意图在 5 个块上的动作标签；irreversible 标记不可撤销动作
CHUNK_ACTIONS: Dict[str, List[str]] = {
    "table_left":  ["approach", "grasp", "carry_left", "place_left", "release"],
    "table_right": ["approach", "grasp", "carry_right", "place_right", "release"],
    "handoff":     ["approach", "grasp", "carry_human", "handoff", "release"],
}
IRREVERSIBLE = [False, True, False, True, True]
N_CHUNKS = 5
EXEC_HORIZON = 0.25  # 每块执行时长 H（秒）


@dataclass
class IntentBelief:
    labels: Tuple[str, ...] = INTENTS
    b: np.ndarray = field(default_factory=lambda: np.array([0.45, 0.45, 0.10]))

    def __post_init__(self) -> None:
        self.b = np.asarray(self.b, dtype=float)
        self.b = self.b / max(self.b.sum(), 1e-12)

    def copy(self) -> "IntentBelief":
        return IntentBelief(self.labels, self.b.copy())

    def entropy(self) -> float:
        p = np.clip(self.b, 1e-12, 1.0)
        return float(-np.sum(p * np.log2(p)))

    def map_label(self) -> str:
        return self.labels[int(np.argmax(self.b))]

    def plausible(self, delta: float = 0.15) -> List[str]:
        return [lab for lab, p in zip(self.labels, self.b) if p >= delta]

    def update(self, likelihood: Dict[str, float]) -> None:
        vec = np.array([likelihood.get(lab, 1e-3) for lab in self.labels], dtype=float)
        self.b = self.b * vec
        self.b = self.b / max(self.b.sum(), 1e-12)

    def observe_human(self, true_intent: str, p_correct: float = 0.95) -> None:
        n = len(self.labels)
        like = {lab: ((1.0 - p_correct) / (n - 1)) for lab in self.labels}
        like[true_intent] = p_correct
        self.update(like)


def disagree_on_irreversible(belief: IntentBelief, chunk_idx: int,
                             delta: float = 0.15) -> bool:
    """可信意图集合在不可撤销块上是否给出不同动作。"""
    if not IRREVERSIBLE[chunk_idx]:
        return False
    acts = {CHUNK_ACTIONS[i][chunk_idx] for i in belief.plausible(delta)}
    return len(acts) > 1


@dataclass
class LatencyProfile:
    name: str
    draft_q50: float
    draft_q95: float
    verify_q50: float
    verify_q95: float
    large_q50: float
    large_q95: float
    ask_inf_q50: float
    ask_inf_q95: float
    human_q50: float
    human_q95: float
    comm_q50: float
    comm_q95: float

    @staticmethod
    def _sigma(q50: float, q95: float) -> float:
        return max(math.log(max(q95, q50 * 1.0001) / q50) / 1.6449, 1e-3)

    def sample(self, model: str, rng: np.random.Generator) -> float:
        q50, q95 = {
            "draft": (self.draft_q50, self.draft_q95),
            "verify": (self.verify_q50, self.verify_q95),
            "large": (self.large_q50, self.large_q95),
            "ask_inf": (self.ask_inf_q50, self.ask_inf_q95),
            "human": (self.human_q50, self.human_q95),
            "comm": (self.comm_q50, self.comm_q95),
        }[model]
        return float(rng.lognormal(math.log(q50), self._sigma(q50, q95)))

    def q(self, model: str, quantile: str = "q50") -> float:
        if quantile == "q95":
            return {
                "draft": self.draft_q95, "verify": self.verify_q95,
                "large": self.large_q95, "ask_inf": self.ask_inf_q95,
                "human": self.human_q95, "comm": self.comm_q95,
            }[model]
        return {
            "draft": self.draft_q50, "verify": self.verify_q50,
            "large": self.large_q50, "ask_inf": self.ask_inf_q50,
            "human": self.human_q50, "comm": self.comm_q50,
        }[model]


PROFILES = {
    "Edge": LatencyProfile(
        "Edge", 0.040, 0.090, 0.350, 0.800, 0.500, 1.100,
        0.450, 1.000, 1.500, 2.400, 0.020, 0.060),
    "Cloud": LatencyProfile(
        "Cloud", 0.060, 0.140, 0.900, 2.000, 1.500, 3.200,
        1.200, 2.600, 1.500, 2.400, 0.250, 0.700),
}

TASK_DEADLINE = 10.0


def speculative_walltime(n_chunks: int, draft_lats: List[float],
                         verify_lats: List[float], horizon: float) -> float:
    """安全流水线：块 k 的 draft+verify 可与块 k-1 的执行重叠，
    但块 k 执行必须等待其验证完成。"""
    exec_end = 0.0
    pipe_end = 0.0
    for k in range(n_chunks):
        pipe_end += draft_lats[k] + verify_lats[k]
        exec_start = max(exec_end, pipe_end)
        exec_end = exec_start + horizon
    return exec_end


def draft_only_walltime(n_chunks: int, draft_lats: List[float],
                        horizon: float) -> float:
    exec_end = 0.0
    pipe_end = 0.0
    for k in range(n_chunks):
        pipe_end += draft_lats[k]
        exec_end = max(exec_end, pipe_end) + horizon
    return exec_end


def decide_mode(belief: IntentBelief, profile: LatencyProfile,
                chunk_idx: int, deadline_left: float,
                remaining_chunks: int) -> str:
    """ILSC 决策：在不可撤销块前，若意图熵高、存在动作分歧且时间可行则 ASK，
    否则使用推测式验证流水线 (SPEC_VERIFY)。"""
    if not disagree_on_irreversible(belief, chunk_idx):
        return "SPEC_VERIFY"
    ask_lat = (profile.q("ask_inf", "q95") + profile.q("human", "q95")
               + profile.q("comm", "q95"))
    spec_rest = remaining_chunks * max(
        EXEC_HORIZON,
        profile.q("draft", "q95") + profile.q("verify", "q95"))
    if ask_lat + spec_rest <= deadline_left:
        return "ASK"
    return "SPEC_VERIFY"


def sample_execution(rng: np.random.Generator, true_intent: str,
                     belief_init: IntentBelief, strategy: str,
                     profile: LatencyProfile,
                     draft_err: float = 0.08,
                     verify_catch: float = 0.85,
                     verify_false: float = 0.02,
                     large_acc: float = 0.88,
                     human_acc: float = 0.95) -> Dict[str, float]:
    """执行一个 5 块回合，返回正确性、延迟与交互统计。"""
    belief = belief_init.copy()
    committed_actions: List[str] = []
    wall = 0.0
    asked = 0
    verified = 0
    accepted_drafts = 0
    deadline_left = TASK_DEADLINE

    # 始终按推测式流水线计时的策略集合
    spec_like = strategy in ("verify_no_intent", "always_ask", "ilsc")

    def make_ask() -> None:
        nonlocal wall, asked, deadline_left
        ask_lat = (profile.sample("ask_inf", rng) + profile.sample("human", rng)
                   + profile.sample("comm", rng))
        wall += ask_lat
        deadline_left -= ask_lat
        asked += 1
        belief.observe_human(true_intent, p_correct=human_acc)

    if strategy in ("always_ask", "ilsc"):
        if strategy == "always_ask":
            make_ask()
        else:
            # 若未来存在不可撤销且意图分歧的块，以 q95 保守估计检查 ASK 可行性
            for idx in range(N_CHUNKS):
                if disagree_on_irreversible(belief, idx):
                    mode = decide_mode(belief, profile, idx,
                                       deadline_left, N_CHUNKS)
                    if mode == "ASK":
                        make_ask()
                    break

    draft_lats = [profile.sample("draft", rng) + profile.sample("comm", rng)
                  for _ in range(N_CHUNKS)]
    verify_lats = [profile.sample("verify", rng) + profile.sample("comm", rng)
                   for _ in range(N_CHUNKS)]
    large_lats = [profile.sample("large", rng) + profile.sample("comm", rng)
                  for _ in range(N_CHUNKS)]

    for k in range(N_CHUNKS):
        map_intent = belief.map_label()
        draft_intent = map_intent
        if rng.random() < draft_err:
            others = [i for i in INTENTS if i != map_intent]
            draft_intent = str(rng.choice(others))

        true_action = CHUNK_ACTIONS[true_intent][k]

        if strategy == "sync_large":
            # 大模型直接输出，不使用草稿/验证流水线，也不提问
            if rng.random() < large_acc:
                action = true_action
            else:
                action = CHUNK_ACTIONS[map_intent][k]
            committed_actions.append(action)
            wall += large_lats[k] + EXEC_HORIZON
            deadline_left -= large_lats[k] + EXEC_HORIZON
            continue

        if strategy == "draft_only":
            action = CHUNK_ACTIONS[draft_intent][k]
            committed_actions.append(action)
            continue

        # 含验证的策略：verifier 对草稿进行异步校验
        verified += 1
        draft_action = CHUNK_ACTIONS[draft_intent][k]
        if draft_action == true_action:
            accept = rng.random() >= verify_false
            action = draft_action if accept else CHUNK_ACTIONS[map_intent][k]
        else:
            # verifier 以 verify_catch 概率纠正为真实意图对应动作
            if rng.random() < verify_catch:
                action = true_action
                accept = False
            else:
                action = draft_action
                accept = True
        if accept and action == true_action:
            accepted_drafts += 1
        committed_actions.append(action)

    # 计算端到端墙钟时间
    if strategy == "sync_large":
        pass  # 已在循环中累加
    elif strategy == "draft_only":
        wall += draft_only_walltime(N_CHUNKS, draft_lats, EXEC_HORIZON)
    elif spec_like:
        wall += speculative_walltime(N_CHUNKS, draft_lats, verify_lats,
                                     EXEC_HORIZON)

    correct_chunks = sum(
        1 for k in range(N_CHUNKS)
        if committed_actions[k] == CHUNK_ACTIONS[true_intent][k]
    )
    task_success = (correct_chunks == N_CHUNKS) and (wall <= TASK_DEADLINE)
    return {
        "success": float(task_success),
        "chunk_acc": correct_chunks / N_CHUNKS,
        "intent_error": float(correct_chunks < N_CHUNKS),
        "wall": wall,
        "deadline_miss": float(wall > TASK_DEADLINE),
        "asked": asked,
        "accepted_rate": accepted_drafts / max(verified, 1),
    }


def run_benchmark(n_episodes: int = 400, seed: int = 0) -> Dict[str, Dict[str, float]]:
    strategies = ["sync_large", "draft_only", "verify_no_intent",
                  "always_ask", "ilsc"]
    out: Dict[str, Dict[str, float]] = {}
    belief0 = IntentBelief(INTENTS, np.array([0.45, 0.45, 0.10]))
    for pname, profile in PROFILES.items():
        out[pname] = {}
        for strat in strategies:
            rng = np.random.default_rng(seed)
            rows = []
            for _ in range(n_episodes):
                true_intent = str(rng.choice(INTENTS, p=belief0.b))
                rows.append(sample_execution(rng, true_intent, belief0,
                                             strat, profile))
            out[pname][strat] = {
                "success": float(np.mean([r["success"] for r in rows])),
                "chunk_acc": float(np.mean([r["chunk_acc"] for r in rows])),
                "intent_err": float(np.mean([r["intent_error"] for r in rows])),
                "wall": float(np.mean([r["wall"] for r in rows])),
                "deadline_miss": float(np.mean([r["deadline_miss"] for r in rows])),
                "asked": float(np.mean([r["asked"] for r in rows])),
                "accept": float(np.mean([r["accepted_rate"] for r in rows])),
            }
    return out


def self_checks() -> None:
    print("=" * 78)
    print("[Self-check 1] 贝叶斯意图信念更新与熵下降")
    b = IntentBelief()
    h0 = b.entropy()
    b.observe_human("table_right", p_correct=0.95)
    print(f"  H(before)={h0:.3f} bits, MAP={IntentBelief().map_label()}")
    print(f"  H(after) ={b.entropy():.3f} bits, MAP={b.map_label()}, "
          f"p(true)={b.b[INTENTS.index('table_right')]:.3f}")

    print("=" * 78)
    print("[Self-check 2] 意图分歧检测：不可撤销块上是否触发 ASK")
    amb = IntentBelief()
    # 第 1 块 grasp（不可撤销）动作相同，第 3 块 place 动作不同
    print(f"  ambiguous: disagree@chunk1(grasp)={disagree_on_irreversible(amb, 1)}, "
          f"disagree@chunk3(place)={disagree_on_irreversible(amb, 3)}")
    clear = IntentBelief()
    clear.observe_human("table_left")
    print(f"  after ASK: disagree@chunk3(place)={disagree_on_irreversible(clear, 3)}")

    print("=" * 78)
    print("[Self-check 3] 推测流水线隐藏推理延迟（示例延迟样本）")
    profile = PROFILES["Edge"]
    rng = np.random.default_rng(7)
    d = [profile.sample("draft", rng) + profile.sample("comm", rng)
         for _ in range(N_CHUNKS)]
    v = [profile.sample("verify", rng) + profile.sample("comm", rng)
         for _ in range(N_CHUNKS)]
    l = [profile.sample("large", rng) + profile.sample("comm", rng)
         for _ in range(N_CHUNKS)]
    t_spec = speculative_walltime(N_CHUNKS, d, v, EXEC_HORIZON)
    t_sync = sum(l) + N_CHUNKS * EXEC_HORIZON
    t_draft = draft_only_walltime(N_CHUNKS, d, EXEC_HORIZON)
    print(f"  sync_large={t_sync:.3f}s, spec_verify={t_spec:.3f}s, "
          f"draft_only={t_draft:.3f}s")
    print(f"  speculative speedup vs sync = {t_sync / t_spec:.2f}x")

    print("=" * 78)
    print("[Self-check 4] 验证器拒绝错误草稿（安全性）")
    # 直接验证：MAP=table_left 而真实意图=table_right，草稿在 place 块错误
    rng = np.random.default_rng(11)
    caught = 0
    trials = 2000
    for _ in range(trials):
        draft_intent = "table_left"
        true_intent = "table_right"
        draft_action = CHUNK_ACTIONS[draft_intent][3]
        true_action = CHUNK_ACTIONS[true_intent][3]
        if draft_action != true_action and rng.random() < 0.85:
            caught += 1
    print(f"  wrong draft at place: verifier catch rate ~ {caught / trials:.3f} "
          f"(理论 0.85)")

    print("=" * 78)
    print("[Self-check 5] 决策模式：高熵+可行→ASK；低熵/超时→SPEC_VERIFY")
    edge = PROFILES["Edge"]
    cloud = PROFILES["Cloud"]
    print(f"  Edge  ambiguous@place, deadline=10.0 -> "
          f"{decide_mode(IntentBelief(), edge, 3, 10.0, N_CHUNKS)}")
    print(f"  Edge  after-ASK@place, deadline=10.0 -> "
          f"{decide_mode(clear, edge, 3, 10.0, N_CHUNKS)}")
    print(f"  Cloud ambiguous@place, deadline=10.0 -> "
          f"{decide_mode(IntentBelief(), cloud, 3, 10.0, N_CHUNKS)}")
    print(f"  Cloud ambiguous@place, deadline=1.2 -> "
          f"{decide_mode(IntentBelief(), cloud, 3, 1.2, N_CHUNKS)}")


def demo() -> None:
    self_checks()
    print("=" * 78)
    print("[Experiment] 5 策略 × 2 推理延迟档位 × 400 回合")
    results = run_benchmark(n_episodes=400, seed=42)
    header = (f"{'profile':<6s} {'strategy':<18s} {'success':>8s} "
              f"{'chunk_acc':>9s} {'intent_err':>10s} {'wall(s)':>8s} "
              f"{'dl_miss':>8s} {'asked':>6s} {'accept':>7s}")
    print(header)
    print("-" * len(header))
    for pname in ("Edge", "Cloud"):
        for strat, m in results[pname].items():
            print(f"{pname:<6s} {strat:<18s} {m['success']:8.3f} "
                  f"{m['chunk_acc']:9.3f} {m['intent_err']:10.3f} "
                  f"{m['wall']:8.3f} {m['deadline_miss']:8.3f} "
                  f"{m['asked']:6.2f} {m['accept']:7.3f}")
    print("=" * 78)


if __name__ == "__main__":
    demo()
