from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any, Callable, Set
from collections import defaultdict
import numpy as np


# ==================== 基础数据结构 ====================

@dataclass
class Material:
    name: str
    kind: str
    energy: float
    risk: float
    fto: bool
    applies_to: Set[str]
    switch_cost: Dict[str, float] = field(default_factory=dict)

    def switch_cost_to(self, other: "Material") -> float:
        return self.switch_cost.get(other.name, 0.5)


@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.05, "anxious": 0.18, "excited": 0.08, "fatigued": 0.12}[self.label]

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.55, "excited": 1.1, "fatigued": 0.7}[self.label]

    @property
    def idx(self) -> int:
        return ["calm", "anxious", "excited", "fatigued"].index(self.label)


@dataclass
class Skill:
    """技能契约：pre / policy / termination / verify / material / recovery。"""
    name: str
    kind: str
    verify: Callable[[Dict[str, Any]], bool]
    materials: List[Material]
    max_steps: int = 50
    success_rate: float = 0.5
    passed: bool = False
    selected_material: Optional[Material] = None
    embedding: Optional[np.ndarray] = None

    def terminate(self, state: Dict[str, Any]) -> bool:
        return self.verify(state) or state.get("timeout", False)


# ==================== 1. 事件自动机 -> 技能分解 ====================

class EventAutomaton:
    def __init__(self, states: List[str], start: str, accepts: Set[str],
                 milestones: Set[str], transitions: Dict[Tuple[str, str], str]):
        self.states = states
        self.start = start
        self.accepts = accepts
        self.milestones = milestones | accepts
        self.transitions = transitions
        self.cur = start
        self.history: List[str] = [start]

    def step(self, event: str) -> Optional[str]:
        key = (self.cur, event)
        if key in self.transitions:
            self.cur = self.transitions[key]
            self.history.append(self.cur)
            return self.cur
        return None

    def is_milestone(self, state: str) -> bool:
        return state in self.milestones

    def is_done(self, state: str) -> bool:
        return state in self.accepts

    def reset(self) -> None:
        self.cur = self.start
        self.history = [self.start]


class SkillDecomposer:
    """把自动机轨迹切成技能序列；每段绑定验证谓词与材料契约。"""

    def __init__(self, automaton: EventAutomaton,
                 material_lib: Dict[str, Material]):
        self.automaton = automaton
        self.material_lib = material_lib

    def decompose(self, events: List[str]) -> List[Skill]:
        skills: List[Skill] = []
        buf: List[str] = []
        auto = self.automaton
        auto.reset()
        idx = 0
        for ev in events:
            nxt = auto.step(ev)
            buf.append(ev)
            if nxt is None:
                continue
            if auto.is_milestone(nxt):
                skills.append(self._make_skill(idx, buf, nxt))
                buf = []
                idx += 1
        if buf:
            skills.append(self._make_skill(idx, buf, auto.cur))
        return skills

    def _make_skill(self, idx: int, events: List[str], end_state: str) -> Skill:
        kind = self._infer_kind(end_state, events)
        allowed = [m for m in self.material_lib.values()
                   if kind in m.applies_to or "any" in m.applies_to]
        return Skill(
            name=f"skill_{idx}_{kind}",
            kind=kind,
            verify=self._default_verify(kind),
            materials=allowed,
            success_rate=0.5,
        )

    @staticmethod
    def _infer_kind(end_state: str, events: List[str]) -> str:
        es = end_state.lower()
        ev = " ".join(events).lower()
        if "handoff" in es or "release" in ev:
            return "handoff"
        if "place" in es or "place" in ev:
            return "place"
        if "carry" in es or "carry" in ev:
            return "carry"
        if "grasp" in es or "grasp" in ev:
            return "grasp"
        if "reach" in es or "reach" in ev:
            return "approach"
        return "navigate"

    @staticmethod
    def _default_verify(kind: str) -> Callable[[Dict[str, Any]], bool]:
        def _v(world: Dict[str, Any]) -> bool:
            return {
                "grasp": world.get("grip_force_ok", False),
                "place": world.get("pose_and_force_ok", False),
                "handoff": world.get("handoff_ok", False),
                "carry": world.get("object_at_goal", False),
            }.get(kind, world.get("target_in_reach", False))
        return _v


# ==================== 2. 材料选型（承袭第 2 轮） ====================

class MaterialSelector:
    def __init__(self, material_lib: Dict[str, Material],
                 lambda_energy: float = 1.0, lambda_risk: float = 2.0,
                 lambda_switch: float = 0.5, safety_margin: float = 0.30):
        self.material_lib = material_lib
        self.lambda_energy = lambda_energy
        self.lambda_risk = lambda_risk
        self.lambda_switch = lambda_switch
        self.safety_margin = safety_margin
        self.last_material: Optional[Material] = None

    def margin(self, material: Material, state: Dict[str, Any]) -> float:
        base = 0.95
        pen = (0.1 * state.get("slope_deg", 0.0) / 30.0
               + 0.1 * state.get("roughness", 0.1)
               + 0.05 * state.get("arm_reach", 0.0)
               + 0.04 * state.get("speed_norm", 0.5)
               + 0.1 * material.risk)
        return max(0.0, min(1.0, base - pen))

    def select(self, skill: Skill, state: Dict[str, Any], affect: Affect
               ) -> Tuple[Optional[Material], float]:
        req = self.safety_margin + affect.margin_boost
        pool = list(skill.materials) if skill.materials else list(self.material_lib.values())
        candidates = []
        for m in pool:
            if not m.fto:
                continue
            if state.get("battery", 1.0) <= 0.1:
                continue
            marg = self.margin(m, state)
            if marg < req:
                continue
            sw = self.last_material.switch_cost_to(m) if self.last_material else 0.0
            cost = (self.lambda_energy * m.energy
                    + self.lambda_risk * m.risk * (1.0 - marg)
                    + self.lambda_switch * sw)
            candidates.append((m, cost))
        if not candidates:
            return None, float("inf")
        candidates.sort(key=lambda x: x[1])
        best, cost = candidates[0]
        self.last_material = best
        return best, cost

    def reset(self) -> None:
        self.last_material = None


# ==================== 3. 单模型多任务技能策略 ====================

class UnifiedSkillPolicy:
    """一个共享主干 + 技能低秩适配器 + 任务/人像条件化。

    π_θ(a | s, τ, o, p, m) = head( trunk(s) + Adapter_o(trunk(s))
                                    + e_task(τ) + e_affect(p) )，再按材料缩放。
    """

    def __init__(self, state_dim: int, hidden: int, action_dim: int,
                 n_tasks: int, n_skills: int, n_affects: int = 4,
                 rank: int = 2, seed: int = 0):
        rng = np.random.default_rng(seed)
        self.state_dim, self.hidden, self.action_dim = state_dim, hidden, action_dim
        self.n_tasks, self.n_skills, self.n_affects = n_tasks, n_skills, n_affects
        self.rank = rank
        self.params: Dict[str, np.ndarray] = {
            "W1": rng.normal(0, 0.3, (state_dim, hidden)),
            "b1": np.zeros(hidden),
            "Wout": rng.normal(0, 0.3, (hidden, action_dim)),
            "bout": np.zeros(action_dim),
            "task_emb": rng.normal(0, 0.1, (n_tasks, hidden)),
            "affect_emb": rng.normal(0, 0.1, (n_affects, hidden)),
            "U": rng.normal(0, 0.05, (n_skills, hidden, rank)) if rank > 0 else np.zeros((n_skills, hidden, 0)),
            "V": rng.normal(0, 0.05, (n_skills, rank, hidden)) if rank > 0 else np.zeros((n_skills, 0, hidden)),
        }
        self._m = {k: np.zeros_like(v) for k, v in self.params.items()}
        self._v = {k: np.zeros_like(v) for k, v in self.params.items()}
        self._t = 0

    def forward(self, x: np.ndarray, task: np.ndarray, skill: np.ndarray,
                affect: np.ndarray, affect_scale: np.ndarray) -> Tuple[np.ndarray, Dict[str, Any]]:
        p = self.params
        z = np.tanh(x @ p["W1"] + p["b1"])
        if self.rank > 0:
            U = p["U"][skill]          # (B, h, r)
            V = p["V"][skill]          # (B, r, h)
            inner = np.einsum("bh,bhr->br", z, U)
            adapt = np.einsum("br,brh->bh", inner, V)
        else:
            inner = np.zeros((z.shape[0], 0))
            adapt = np.zeros_like(z)
        u = z + adapt + p["task_emb"][task] + p["affect_emb"][affect]
        y = (u @ p["Wout"] + p["bout"]) * affect_scale[:, None]
        cache = {"x": x, "z": z, "inner": inner, "u": u,
                 "task": task, "skill": skill, "affect": affect,
                 "affect_scale": affect_scale}
        return y, cache

    def loss_grad(self, x: np.ndarray, y_true: np.ndarray, task: np.ndarray,
                  skill: np.ndarray, affect: np.ndarray, affect_scale: np.ndarray
                  ) -> Tuple[float, Dict[str, np.ndarray]]:
        y, c = self.forward(x, task, skill, affect, affect_scale)
        B = x.shape[0]
        err = y - y_true
        loss = float(np.mean(np.sum(err ** 2, axis=1)))
        dy = 2.0 * err / B
        dy = dy * c["affect_scale"][:, None]
        p = self.params
        grads = {k: np.zeros_like(v) for k, v in p.items()}
        grads["Wout"] = c["u"].T @ dy
        grads["bout"] = dy.sum(axis=0)
        du = dy @ p["Wout"].T
        np.add.at(grads["task_emb"], task, du)
        np.add.at(grads["affect_emb"], affect, du)
        dz = du.copy()
        if self.rank > 0:
            for s in np.unique(skill):
                mask = skill == s
                z_s = c["z"][mask]
                du_s = du[mask]
                inner_s = c["inner"][mask]
                V_s = p["V"][s]
                grads["V"][s] += inner_s.T @ du_s
                dinner = du_s @ V_s.T
                grads["U"][s] += z_s.T @ dinner
                dz[mask] += dinner @ p["U"][s].T
        dz = dz * (1.0 - c["z"] ** 2)
        grads["W1"] = x.T @ dz
        grads["b1"] = dz.sum(axis=0)
        return loss, grads

    def step(self, grads: Dict[str, np.ndarray], lr: float = 0.03) -> None:
        self._t += 1
        b1, b2, eps = 0.9, 0.999, 1e-8
        for k, g in grads.items():
            self._m[k] = b1 * self._m[k] + (1 - b1) * g
            self._v[k] = b2 * self._v[k] + (1 - b2) * (g ** 2)
            mhat = self._m[k] / (1 - b1 ** self._t)
            vhat = self._v[k] / (1 - b2 ** self._t)
            self.params[k] -= lr * mhat / (np.sqrt(vhat) + eps)

    def n_params(self) -> int:
        return int(sum(v.size for v in self.params.values()))


def _flatten_grads(grads: Dict[str, np.ndarray], keys: List[str]) -> np.ndarray:
    return np.concatenate([grads[k].ravel() for k in keys])


def _unflatten_like(vec: np.ndarray, grads: Dict[str, np.ndarray],
                    keys: List[str]) -> Dict[str, np.ndarray]:
    out = {k: v.copy() for k, v in grads.items()}
    pos = 0
    for k in keys:
        n = grads[k].size
        out[k] = vec[pos:pos + n].reshape(grads[k].shape)
        pos += n
    return out


def pcgrad_merge(group_grads: List[Dict[str, np.ndarray]],
                 shared_keys: List[str]) -> Dict[str, np.ndarray]:
    """PCGrad：冲突梯度在共享子空间投影后平均；适配器/嵌入按组平均。"""
    merged = {k: np.mean([g[k] for g in group_grads], axis=0)
              for k in group_grads[0].keys()}
    flat = [_flatten_grads(g, shared_keys) for g in group_grads]
    proj = [f.copy() for f in flat]
    for i in range(len(proj)):
        for j in range(len(proj)):
            if i == j:
                continue
            dot = float(np.dot(proj[i], flat[j]))
            if dot < 0:
                denom = float(np.dot(flat[j], flat[j])) + 1e-12
                proj[i] -= dot / denom * flat[j]
    mean_shared = np.mean(proj, axis=0)
    # 只覆写共享 key；其余保持逐 key 平均
    ref_grads = group_grads[0]
    pos = 0
    for k in shared_keys:
        n = ref_grads[k].size
        merged[k] = mean_shared[pos:pos + n].reshape(ref_grads[k].shape)
        pos += n
    return merged


# ==================== 4. 技能学习/调度与训练器 ====================

class SkillScheduler:
    """高层技能选择：按成功统计与验证掩码选下一技能。"""

    def __init__(self, skills: List[Skill], epsilon: float = 0.05):
        self.skills = skills
        self.epsilon = epsilon
        self.attempts = defaultdict(int)
        self.successes = defaultdict(int)

    def select(self, state: Dict[str, Any]) -> Optional[Skill]:
        feasible = [s for s in self.skills
                    if not s.passed and not state.get(f"{s.kind}_done", False)]
        if not feasible:
            return None
        scores = []
        for s in feasible:
            n = self.attempts[s.name]
            mean = (self.successes[s.name] + 1.0) / (n + 2.0)
            bonus = np.sqrt(np.log(n + 2.0) / (n + 1.0))
            scores.append(mean + 0.2 * bonus)
        return feasible[int(np.argmax(scores))]

    def update(self, skill: Skill, ok: bool) -> None:
        self.attempts[skill.name] += 1
        self.successes[skill.name] += int(ok)
        skill.success_rate = self.successes[skill.name] / max(1, self.attempts[skill.name])


@dataclass
class TrainingData:
    x: np.ndarray
    y: np.ndarray
    task: np.ndarray
    skill: np.ndarray
    affect: np.ndarray
    affect_scale: np.ndarray


def make_dataset(seed: int = 0, state_dim: int = 6, hidden: int = 12,
                 action_dim: int = 2, n_tasks: int = 4, n_skills: int = 4,
                 n_affects: int = 4, n_per_pair: int = 40,
                 holdout: Tuple[int, int] = (3, 3)) -> Tuple[Dict[Tuple[int, int], TrainingData],
                                                              Dict[Tuple[int, int], TrainingData], Dict[str, Any]]:
    rng = np.random.default_rng(seed)
    true_W1 = rng.normal(0, 0.5, (state_dim, hidden))
    true_Wout = rng.normal(0, 0.5, (hidden, action_dim))
    true_task = rng.normal(0, 0.4, (n_tasks, hidden))
    true_affect = rng.normal(0, 0.2, (n_affects, hidden))
    true_U = rng.normal(0, 0.25, (n_skills, hidden, 2))
    true_V = rng.normal(0, 0.25, (n_skills, 2, hidden))
    true = {"W1": true_W1, "Wout": true_Wout, "task": true_task,
            "affect": true_affect, "U": true_U, "V": true_V}

    def gen(task_id, skill_id, n, seed_offset=0):
        r = np.random.default_rng(seed * 1000 + task_id * 100 + skill_id * 10 + seed_offset)
        x = r.uniform(-1, 1, (n, state_dim))
        aff = r.integers(0, n_affects, n)
        scale = r.uniform(0.6, 1.1, n)
        z = np.tanh(x @ true_W1)
        inner = np.einsum("bh,hr->br", z, true_U[skill_id])
        adapt = np.einsum("br,rh->bh", inner, true_V[skill_id])
        u = z + adapt + true_task[task_id][None, :] + true_affect[aff]
        y = (u @ true_Wout) * scale[:, None]
        data = TrainingData(x=x, y=y,
                            task=np.full(n, task_id),
                            skill=np.full(n, skill_id),
                            affect=aff,
                            affect_scale=scale)
        return data

    train, test = {}, {}
    for t in range(n_tasks):
        for s in range(n_skills):
            if (t, s) == holdout:
                test[(t, s)] = gen(t, s, 200)
            else:
                train[(t, s)] = gen(t, s, n_per_pair)
                test[(t, s)] = gen(t, s, 100, seed_offset=1)
    return train, test, true


def evaluate(policy: UnifiedSkillPolicy, data: Dict[Tuple[int, int], TrainingData] | TrainingData,
             holdout: Optional[Tuple[int, int]] = None) -> float:
    if isinstance(data, dict):
        vals = []
        for key, d in data.items():
            if holdout is not None and key != holdout:
                continue
            y, _ = policy.forward(d.x, d.task, d.skill, d.affect, d.affect_scale)
            vals.append(float(np.mean(np.sum((y - d.y) ** 2, axis=1))))
        return float(np.mean(vals))
    d = data
    y, _ = policy.forward(d.x, d.task, d.skill, d.affect, d.affect_scale)
    return float(np.mean(np.sum((y - d.y) ** 2, axis=1)))


def train_single_model(train: Dict[Tuple[int, int], TrainingData],
                       n_tasks: int, n_skills: int, rank: int,
                       use_pcgrad: bool, seed: int = 0, steps: int = 500,
                       lr: float = 0.03) -> UnifiedSkillPolicy:
    policy = UnifiedSkillPolicy(state_dim=6, hidden=12, action_dim=2,
                                n_tasks=n_tasks, n_skills=n_skills,
                                n_affects=4, rank=rank, seed=seed)
    shared_keys = ["W1", "b1", "Wout", "bout", "affect_emb"]
    rng = np.random.default_rng(seed + 123)
    keys = list(train.keys())
    for _ in range(steps):
        groups = []
        for key in keys:
            d = train[key]
            idx = rng.integers(0, len(d.x), size=12)
            loss, g = policy.loss_grad(d.x[idx], d.y[idx], d.task[idx],
                                       d.skill[idx], d.affect[idx], d.affect_scale[idx])
            groups.append(g)
        merged = pcgrad_merge(groups, shared_keys) if use_pcgrad else {
            k: np.mean([g[k] for g in groups], axis=0) for k in groups[0].keys()
        }
        policy.step(merged, lr=lr)
    return policy


# ==================== 5. 合成演示 ====================

def build_materials() -> Dict[str, Material]:
    return {
        "soft_gripper": Material("soft_gripper", "gripper", 0.4, 0.2, True,
                                 {"grasp", "handoff", "place", "any"},
                                 {"hard_gripper": 0.8, "magnetic_gripper": 0.6}),
        "hard_gripper": Material("hard_gripper", "gripper", 0.6, 0.4, True,
                                 {"grasp", "carry", "place", "any"},
                                 {"soft_gripper": 0.8, "magnetic_gripper": 0.5}),
        "magnetic_gripper": Material("magnetic_gripper", "gripper", 0.3, 0.3, False,
                                     {"carry", "place"},
                                     {"soft_gripper": 0.6, "hard_gripper": 0.5}),
        "low_impedance": Material("low_impedance", "impedance", 0.3, 0.2, True,
                                  {"grasp", "handoff", "place", "any"}),
        "high_impedance": Material("high_impedance", "impedance", 0.5, 0.3, True,
                                   {"carry"}),
    }


def build_automaton() -> EventAutomaton:
    states = ["start", "reached", "grasped", "carried", "placed", "done"]
    transitions = {
        ("start", "reach_target"): "reached",
        ("reached", "grasp_success"): "grasped",
        ("grasped", "carry_complete"): "carried",
        ("carried", "place_ok"): "placed",
        ("placed", "release_ok"): "done",
    }
    return EventAutomaton(states, "start", {"done"},
                          {"reached", "grasped", "carried", "placed"}, transitions)


def demo() -> None:
    print("=" * 72)
    print("[Demo 1] 事件自动机 -> 技能契约序列")
    mats = build_materials()
    dec = SkillDecomposer(build_automaton(), mats)
    events = ["reach_target", "grasp_success", "carry_complete", "place_ok", "release_ok"]
    skills = dec.decompose(events)
    for s in skills:
        print(f"  {s.name:<20s} kind={s.kind:<9s} max_steps={s.max_steps} "
              f"materials={[m.name for m in s.materials]}")

    print("=" * 72)
    print("[Demo 2] 单模型多任务技能学习：低秩适配器 + 任务/人像条件化")
    train, test, _ = make_dataset(seed=7)
    holdout = (3, 3)
    separate_per_pair = (6 * 12 + 12 + 12 * 2 + 2) * len(train) + 4 * 12 + 4 * 2
    configs = [
        ("single-no-adapter", 0, False),
        ("single-adapter-avg", 2, False),
        ("single-adapter-pcgrad", 2, True),
    ]
    results = {}
    for name, rank, use_pcgrad in configs:
        pol = train_single_model(train, n_tasks=4, n_skills=4, rank=rank,
                                 use_pcgrad=use_pcgrad, seed=3, steps=400, lr=0.03)
        seen = float(np.mean([evaluate(pol, d) for d in test.values()
                              if d.task[0] != holdout[0] or d.skill[0] != holdout[1]]))
        unseen = evaluate(pol, test, holdout=holdout)
        results[name] = (seen, unseen, pol.n_params())
        print(f"  {name:<24s} params={pol.n_params():<5d} "
              f"seen_MSE={seen:.4f} holdout_pair_MSE={unseen:.4f}")

    # 真正留出组合：从训练集去掉 (3,3)，重新训练
    train_no_hold = {k: v for k, v in train.items() if k != holdout}
    pol = train_single_model(train_no_hold, n_tasks=4, n_skills=4, rank=2,
                             use_pcgrad=True, seed=3, steps=400, lr=0.03)
    unseen = evaluate(pol, test, holdout=holdout)
    print(f"  {'leave-one-pair-out':<24s} params={pol.n_params():<5d} "
          f"holdout_pair_MSE={unseen:.4f} (组合泛化)")

    print("=" * 72)
    print("[Demo 3] 参数压缩比（与每任务独立模型比较）")
    print(f"  per-(task,skill) separate models params = {separate_per_pair}")
    best_params = results["single-adapter-pcgrad"][2]
    print(f"  UniSkill-MT single model params        = {best_params}")
    print(f"  compression ratio                      = {separate_per_pair / best_params:.2f}x")

    print("=" * 72)
    print("[Demo 4] FTO 感知材料选型 + 人像约束")
    sel = MaterialSelector(mats)
    affect = Affect("anxious", 0.8)
    state = {"slope_deg": 5, "roughness": 0.2, "arm_reach": 0.2,
             "speed_norm": 0.4, "battery": 0.9}
    for s in skills:
        mat, cost = sel.select(s, state, affect)
        print(f"  {s.name:<20s} kind={s.kind:<9s} selected={mat.name if mat else 'None':<16s} cost={cost:.3f}")

    print("=" * 72)
    print("[Demo 5] 技能验证/回滚 + 成功统计")
    sched = SkillScheduler(skills)
    states = [
        {"target_in_reach": True},
        {"grip_force_ok": False},   # grasp 失败：回滚当前技能
        {"grip_force_ok": True},    # grasp 重试成功
        {"object_at_goal": True},
        {"pose_and_force_ok": True},
        {"handoff_ok": True},
    ]
    k = 0
    for st in states:
        if k >= len(skills):
            break
        cur = skills[k]
        ok = cur.verify(st)
        sched.update(cur, ok)
        cur.passed = ok
        print(f"  {cur.name:<20s} verify={ok} success_rate={cur.success_rate:.2f} "
              f"passed={cur.passed}")
        if ok:
            k += 1
        else:
            print("    -> 回滚当前技能，不撤销已通过技能")
    print(f"  all_passed={k == len(skills)}")
    print("=" * 72)


if __name__ == "__main__":
    demo()
