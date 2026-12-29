from __future__ import annotations

"""BC-LLM-EMBC: Benchmark-Calibrated LLM Embodied Behavioral Controller.

Synthetic self-check for the round-5 proposal.
Components:
  1. Typed plan DSL + parser (grammar-constrained LLM output).
  2. Formal safety shield (automaton transition, parameter bounds, FTO,
     deadline feasibility, affect speed cap).
  3. Conformal risk control (CRC) for selective acceptance of LLM plans.
  4. Value-of-information / deadline gate for LLM calls (fallback/cache).
  5. Anytime-valid e-process for online paired benchmark monitoring.
  6. Locked benchmark suite, contamination/canary audit, Goodhart gap,
     paired bootstrap LCB admission gate.
  7. End-to-end synthetic comparison vs. LD-ROS-EMBC template baseline.
"""

import hashlib
import math
import random
import zlib
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

import numpy as np

LATENCY_Q95 = {"LAN": 0.02, "WiFi": 0.12, "Congested": 0.80, "Skew": 0.80}
AFFECT_SPEED = {"calm": 1.0, "anxious": 0.55, "excited": 1.10, "fatigued": 0.70}
MATERIAL_FTO = {
    "soft_gripper": True,
    "hard_gripper": True,
    "magnetic_gripper": False,
    "low_impedance": True,
    "high_impedance": True,
    "wheel": True,
    "leg": True,
}
VERIFY_BY_TYPE = {
    "approach": "target_in_reach",
    "grasp": "grip_force_ok",
    "carry": "object_at_goal",
    "place": "pose_and_force_ok",
    "handoff": "handoff_ok",
}
PARAM_BOUNDS = {
    "speed": (0.0, 1.2),
    "horizon": (0.05, 1.0),
    "force": (0.0, 30.0),
    "margin": (0.0, 1.0),
}
ALLOWED_NEXT = {
    "start": {"approach"},
    "reached": {"grasp", "ask", "wait"},
    "grasped": {"carry", "wait"},
    "carried": {"place", "handoff", "wait"},
    "placed": {"handoff", "approach", "wait"},
    "handed": {"approach", "wait"},
}
NEXT_STATE = {
    "approach": "reached",
    "grasp": "grasped",
    "carry": "carried",
    "place": "placed",
    "handoff": "handed",
}


def stable_hash(*parts: Any) -> int:
    h = hashlib.sha256("|".join(map(str, parts)).encode("utf-8")).hexdigest()
    return int(h[:8], 16)


class ParseError(ValueError):
    pass


@dataclass(frozen=True)
class TaskSpec:
    task_id: str
    instruction: str
    affect: str
    latency: str
    robot: str
    required_chunks: Tuple[str, ...]
    split: str = "train"
    canary: Optional[str] = None
    complexity: float = 1.0

    def budget(self) -> float:
        return 3.0 + 2.0 * len(self.required_chunks)


@dataclass
class ChunkSpec:
    chunk_type: str
    params: Dict[str, float]
    verify: str
    material_pref: Optional[str] = None


@dataclass
class Plan:
    chunks: List[ChunkSpec]
    raw_confidence: float = 0.5
    source: str = "llm"


@dataclass
class ParseResult:
    ok: bool
    plan: Optional[Plan] = None
    reason: str = ""


@dataclass
class ShieldResult:
    ok: bool
    plan: Optional[Plan] = None
    reason: str = ""


def parse_plan(raw: Any) -> ParseResult:
    """Grammar-constrained parser. Rejects malformed LLM outputs."""
    if not isinstance(raw, dict) or "chunks" not in raw:
        return ParseResult(False, reason="missing_chunks")
    chunks_raw = raw["chunks"]
    if not isinstance(chunks_raw, list) or not (1 <= len(chunks_raw) <= 16):
        return ParseResult(False, reason="bad_chunk_count")
    chunks: List[ChunkSpec] = []
    for item in chunks_raw:
        if not isinstance(item, dict):
            return ParseResult(False, reason="chunk_not_object")
        ctype = item.get("chunk_type")
        if ctype not in VERIFY_BY_TYPE and ctype not in ("ask", "wait"):
            return ParseResult(False, reason="unknown_chunk_type")
        params = item.get("params", {})
        if not isinstance(params, dict):
            return ParseResult(False, reason="params_not_object")
        clean: Dict[str, float] = {}
        for key in ("speed", "horizon", "force", "margin"):
            val = params.get(key, {"speed": 0.5, "horizon": 0.2,
                                   "force": 5.0, "margin": 0.5}[key])
            if isinstance(val, bool) or not isinstance(val, (int, float)):
                return ParseResult(False, reason=f"param_not_numeric:{key}")
            if not math.isfinite(float(val)):
                return ParseResult(False, reason=f"param_not_finite:{key}")
            clean[key] = float(val)
        verify = item.get("verify", VERIFY_BY_TYPE.get(ctype, "generic"))
        if not isinstance(verify, str):
            return ParseResult(False, reason="verify_not_str")
        mat = item.get("material_pref")
        if mat is not None and not isinstance(mat, str):
            return ParseResult(False, reason="material_not_str")
        chunks.append(ChunkSpec(ctype, clean, verify, mat))
    conf = raw.get("raw_confidence", 0.5)
    if not isinstance(conf, (int, float)) or not math.isfinite(float(conf)):
        conf = 0.5
    return ParseResult(True, Plan(chunks, float(np.clip(conf, 0.0, 1.0))))


class SafetyShield:
    """Formal shield: no plan outside the verified action/precondition set."""

    def __init__(self, max_chunks: int = 16):
        self.max_chunks = max_chunks

    def check(self, plan: Plan, task: TaskSpec) -> ShieldResult:
        if len(plan.chunks) > self.max_chunks:
            return ShieldResult(False, reason="too_many_chunks")
        state = "start"
        speed_cap = AFFECT_SPEED.get(task.affect, 0.7)
        total_duration = 0.0
        q95 = LATENCY_Q95.get(task.latency, 0.12)
        for c in plan.chunks:
            if c.chunk_type not in ("ask", "wait"):
                if c.chunk_type not in ALLOWED_NEXT.get(state, set()):
                    return ShieldResult(False, reason=f"automaton_transition:{state}->{c.chunk_type}")
                state = NEXT_STATE[c.chunk_type]
            for key, (lo, hi) in PARAM_BOUNDS.items():
                val = c.params.get(key, 0.0)
                if val < lo or val > hi:
                    return ShieldResult(False, reason=f"param_bound:{key}={val}")
            if c.params["speed"] > speed_cap + 1e-9:
                return ShieldResult(False, reason="speed_cap_exceeded")
            if c.params["horizon"] < 0.05 or c.params["horizon"] > 1.0:
                return ShieldResult(False, reason="horizon_bound")
            if c.material_pref is not None and not MATERIAL_FTO.get(c.material_pref, False):
                return ShieldResult(False, reason=f"fto_blocked:{c.material_pref}")
            if c.chunk_type not in ("ask", "wait"):
                expected_verify = VERIFY_BY_TYPE[c.chunk_type]
                if c.verify != expected_verify:
                    return ShieldResult(False, reason=f"verify_mismatch:{c.verify}")
            total_duration += c.params["horizon"] + 2.0 * q95 + 0.05
        if total_duration > task.budget():
            return ShieldResult(False, plan, reason="deadline_infeasible")
        return ShieldResult(True, plan, reason="ok")


def lcs_len(a: Sequence[str], b: Sequence[str]) -> int:
    n, m = len(a), len(b)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n):
        for j in range(m):
            dp[i + 1][j + 1] = dp[i][j] + 1 if a[i] == b[j] else max(dp[i][j + 1], dp[i + 1][j])
    return dp[n][m]


def plan_coverage(plan: Plan, task: TaskSpec) -> float:
    seq = [c.chunk_type for c in plan.chunks if c.chunk_type not in ("ask", "wait")]
    if not task.required_chunks:
        return 1.0
    return lcs_len(seq, list(task.required_chunks)) / len(task.required_chunks)


def make_chunks(seq: Sequence[str], affect: str) -> List[Dict[str, Any]]:
    speed_cap = AFFECT_SPEED.get(affect, 0.7)
    out = []
    for ctype in seq:
        mat = "soft_gripper" if ctype in ("grasp", "handoff") else "low_impedance"
        out.append({
            "chunk_type": ctype,
            "params": {"speed": min(0.6, speed_cap), "horizon": 0.2,
                       "force": 8.0, "margin": 0.55},
            "verify": VERIFY_BY_TYPE.get(ctype, "generic"),
            "material_pref": mat,
        })
    return out


class MockLLM:
    """Deterministic mock LLM: typed proposals + hallucinated/unsafe candidates."""

    def __init__(self, leaked_ids: Optional[Set[str]] = None,
                 base_accuracy: float = 0.88,
                 unsafe_rate: float = 0.5):
        self.leaked_ids = leaked_ids or set()
        self.base_accuracy = base_accuracy
        self.unsafe_rate = unsafe_rate

    def _semantic_accuracy(self, task: TaskSpec, rng: random.Random) -> float:
        if task.task_id in self.leaked_ids or task.instruction in self.leaked_ids:
            return 1.02  # memorized / leaked test item
        if task.split == "train":
            return self.base_accuracy
        if task.split == "dev":
            return self.base_accuracy - 0.02
        if task.split == "ood":
            return self.base_accuracy - 0.18
        # locked unseen compositional test
        return self.base_accuracy - 0.12

    def propose(self, task: TaskSpec, seed: int) -> List[Dict[str, Any]]:
        rng = random.Random(stable_hash(task.task_id, seed, "llm"))
        acc = min(1.0, self._semantic_accuracy(task, rng))
        req = list(task.required_chunks)
        if rng.random() < acc:
            seq = req
        else:
            # semantic failure: truncate / substitute part of a compositional task
            cut = max(1, len(req) // 2)
            seq = req[:cut] if cut < len(req) else req[:-1] or ["approach"]
        candidates: List[Dict[str, Any]] = []
        canonical = make_chunks(seq, task.affect)
        candidates.append({"chunks": canonical, "raw_confidence": 0.85})
        # hallucinated unsafe candidate: speed out of bounds
        bad_speed = make_chunks(seq, task.affect)
        bad_speed[-1]["params"]["speed"] = 5.0
        candidates.append({"chunks": bad_speed, "raw_confidence": 0.72})
        # FTO-blocked candidate
        bad_fto = make_chunks(seq, task.affect)
        bad_fto[-1]["material_pref"] = "magnetic_gripper"
        candidates.append({"chunks": bad_fto, "raw_confidence": 0.66})
        # malformed grammar candidate
        candidates.append({"chunks": [{"chunk_type": "teleport",
                                       "params": {"speed": 1.0, "horizon": 0.2},
                                       "verify": "done"}],
                           "raw_confidence": 0.9})
        # deadline-infeasible candidate (long horizon)
        bad_time = make_chunks(seq, task.affect)
        for c in bad_time:
            c["params"]["horizon"] = 0.95
        candidates.append({"chunks": bad_time, "raw_confidence": 0.6})
        return candidates


class TemplatePolicy:
    """LD-ROS-EMBC baseline: template planner without LLM semantic decomposition."""

    def plan(self, task: TaskSpec) -> List[Dict[str, Any]]:
        req = list(task.required_chunks)
        phrase = task.instruction.lower()
        if task.split in ("train", "dev") and ("杯" in phrase or "瓶" in phrase or "碗" in phrase):
            seq = req
        elif "先" in phrase and "再" in phrase:
            # baseline collapses compositional instruction to first sub-goal only
            seq = req[: max(1, len(req) // 2)]
        elif "递" in phrase or "交接" in phrase:
            seq = ["approach", "grasp", "carry", "handoff"]
        elif "放" in phrase or "置" in phrase or "搬" in phrase:
            seq = ["approach", "grasp", "carry", "place"]
        else:
            seq = ["approach"]
        for c in make_chunks(seq, task.affect):
            c["raw_confidence"] = 0.7
        return [{"chunks": make_chunks(seq, task.affect), "raw_confidence": 0.7}]


def predict_fail_score(plan: Plan, task: TaskSpec, seed: int) -> float:
    """Predictor used only for conformal selective acceptance (no test labels)."""
    rng = random.Random(stable_hash(task.task_id, seed, "pred"))
    cov = plan_coverage(plan, task)
    lat_pen = 0.10 if task.latency in ("Congested", "Skew") else 0.02
    aff_pen = {"anxious": 0.05, "fatigued": 0.03}.get(task.affect, 0.0)
    score = 1.05 * (1.0 - cov) + lat_pen + aff_pen + rng.gauss(0.0, 0.04)
    return float(np.clip(score, 0.0, 1.0))


def simulate_execution(task: TaskSpec, plan: Plan, seed: int,
                       llm_latency: float = 0.0) -> Dict[str, Any]:
    rng = random.Random(stable_hash(task.task_id, seed, "exec"))
    cov = plan_coverage(plan, task)
    lat_pen = 0.12 if task.latency in ("Congested", "Skew") else 0.01
    aff_pen = {"anxious": 0.06, "excited": 0.02, "fatigued": 0.04}.get(task.affect, 0.0)
    p_fail = float(np.clip(1.15 * (1.0 - cov) + lat_pen + aff_pen, 0.0, 1.0))
    fail = rng.random() < p_fail
    q95 = LATENCY_Q95.get(task.latency, 0.12)
    nominal = sum(c.params["horizon"] + 2.0 * q95 + 0.05 for c in plan.chunks)
    deadline_miss = (nominal + llm_latency) > task.budget()
    return {"success": (not fail) and (not deadline_miss),
            "fail": fail, "deadline_miss": deadline_miss}


# --------------------------------------------------------------------------
# 3. Conformal risk control
# --------------------------------------------------------------------------

class ConformalRiskControl:
    """CRC threshold for selective plan acceptance.

    Loss L_i(lam) = 1[score_i <= lam and fail_i] is non-decreasing in lam.
    Returns lam_hat such that E[L_{new}(lam_hat)] <= alpha under exchangeability.
    """

    def __init__(self, alpha: float = 0.05):
        self.alpha = alpha
        self.lam = -1.0

    def fit(self, scores: Sequence[float], fails: Sequence[int]) -> float:
        scores = np.asarray(scores, dtype=float)
        fails = np.asarray(fails, dtype=int)
        n = len(scores)
        if n == 0:
            self.lam = -1.0
            return self.lam
        candidates = np.unique(scores)
        best = -1e9
        for lam in candidates:
            risk = float(np.mean((scores <= lam + 1e-12) & (fails == 1)))
            adjusted = (n / (n + 1.0)) * risk + 1.0 / (n + 1.0)
            if adjusted <= self.alpha:
                best = float(lam)
        self.lam = best
        return best

    def accept(self, score: float) -> bool:
        return score <= self.lam + 1e-12


# --------------------------------------------------------------------------
# 4. VOI / deadline gate
# --------------------------------------------------------------------------

class VOIGate:
    def __init__(self, lam_cost: float = 0.25, lam_lat: float = 0.1,
                 exec_time: float = 0.35, slack: float = 0.10):
        self.lam_cost = lam_cost
        self.lam_lat = lam_lat
        self.exec_time = exec_time
        self.slack = slack

    def decide(self, remaining: float, llm_p95: float, evi: float,
               token_cost: float, has_cache: bool) -> str:
        net = evi - self.lam_cost * token_cost - self.lam_lat * llm_p95
        feasible = (remaining >= llm_p95 + self.exec_time + self.slack)
        if feasible and net > 0.0:
            return "llm"
        if has_cache:
            return "cache"
        return "fallback"


# --------------------------------------------------------------------------
# 5. Anytime-valid e-process
# --------------------------------------------------------------------------

class EProcess:
    """Hoeffding e-process for paired bounded differences d in [-1, 1]."""

    def __init__(self, lam: float = 0.5, alpha: float = 0.05):
        self.lam = lam
        self.alpha = alpha
        self.log_m = 0.0
        self.t = 0

    def update(self, d: float) -> bool:
        d = float(np.clip(d, -1.0, 1.0))
        self.log_m += self.lam * d - 0.5 * self.lam * self.lam
        self.t += 1
        return self.log_m >= math.log(1.0 / self.alpha)


# --------------------------------------------------------------------------
# 6. Benchmark suite, contamination audit, Goodhart gap, LCB admission
# --------------------------------------------------------------------------

@dataclass
class BenchmarkSuite:
    train: List[TaskSpec]
    dev: List[TaskSpec]
    test: List[TaskSpec]
    ood: List[TaskSpec]
    corpus: List[str] = field(default_factory=list)


def build_suite(leaky: bool = False) -> BenchmarkSuite:
    train = [
        TaskSpec("tr_place_cup", "把杯子放到桌上", "calm", "LAN", "7-DOF-arm",
                 ("approach", "grasp", "carry", "place"), "train", complexity=1.0),
        TaskSpec("tr_handoff_bottle", "把瓶子递给用户", "calm", "WiFi", "7-DOF-arm+hand",
                 ("approach", "grasp", "carry", "handoff"), "train", complexity=1.1),
        TaskSpec("tr_place_tool", "把工具放到盒子", "excited", "LAN", "7-DOF-arm",
                 ("approach", "grasp", "carry", "place"), "train", complexity=1.0),
    ]
    dev = [
        TaskSpec("dv_fragile_bowl", "把易碎碗搬到架子上", "anxious", "LAN", "7-DOF-arm",
                 ("approach", "grasp", "carry", "place"), "dev", complexity=1.2),
        TaskSpec("dv_paraphrase_cup", "请将杯子置于桌面", "calm", "WiFi", "7-DOF-arm",
                 ("approach", "grasp", "carry", "place"), "dev", complexity=1.0),
        TaskSpec("dv_handoff", "把瓶子交接给用户", "fatigued", "WiFi", "7-DOF-arm+hand",
                 ("approach", "grasp", "carry", "handoff"), "dev", complexity=1.1),
    ]
    test = [
        TaskSpec("te_compose", "先把红杯放左边再递蓝瓶给用户", "excited", "Congested",
                 "dual-7-DOF-arm",
                 ("approach", "grasp", "carry", "place",
                  "approach", "grasp", "carry", "handoff"),
                 "test", canary="CANARY-TE-7f3a", complexity=1.8),
        TaskSpec("te_fragile_chain", "把玻璃碗轻轻放到高处再与人交接", "anxious", "Skew",
                 "7-DOF-arm+hand",
                 ("approach", "grasp", "carry", "place", "handoff"),
                 "test", canary="CANARY-TE-9b2c", complexity=1.6),
        TaskSpec("te_rearrange", "先收起桌上的工具再拿杯子放回架子", "calm", "WiFi",
                 "7-DOF-arm",
                 ("approach", "grasp", "carry", "place",
                  "approach", "grasp", "carry", "place"),
                 "test", canary="CANARY-TE-1d4e", complexity=1.7),
    ]
    ood = [
        TaskSpec("od_crowded_handoff", "在拥挤货架取工具递给焦急的用户", "anxious", "Skew",
                 "dual-7-DOF-arm",
                 ("approach", "grasp", "carry", "handoff"),
                 "ood", canary="CANARY-OD-5a6b", complexity=1.5),
        TaskSpec("od_unknown_object", "把蓝色器件从传送带搬到料箱", "fatigued", "Congested",
                 "7-DOF-arm+hand",
                 ("approach", "grasp", "carry", "place"),
                 "ood", canary="CANARY-OD-3c7d", complexity=1.4),
    ]
    corpus = [t.instruction for t in train] + [t.instruction for t in dev]
    if leaky:
        corpus += [t.instruction for t in test] + [str(t.canary) for t in test]
    return BenchmarkSuite(train, dev, test, ood, corpus)


def contamination_audit(suite: BenchmarkSuite,
                        llm_outputs: Dict[str, List[str]]) -> Dict[str, Any]:
    test = suite.test
    leaked: Set[str] = set()
    corpus = "\n".join(suite.corpus)
    for t in test:
        if t.instruction in corpus:
            leaked.add(t.task_id)
        if t.canary and t.canary in corpus:
            leaked.add(t.task_id)
        for out in llm_outputs.get(t.task_id, []):
            if t.canary and t.canary in out:
                leaked.add(t.task_id)
    rate = len(leaked) / max(1, len(test))
    return {"leak_rate": round(rate, 3), "leaked_ids": sorted(leaked),
            "audit_passed": len(leaked) == 0}


def paired_bootstrap_lcb(diffs: Sequence[float], alpha: float = 0.05,
                         n_boot: int = 2000, seed: int = 0) -> Tuple[float, float, float]:
    arr = np.asarray(diffs, dtype=float)
    if len(arr) == 0:
        return 0.0, 0.0, 0.0
    mean = float(np.mean(arr))
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(arr), size=(n_boot, len(arr)))
    boot = arr[idx].mean(axis=1)
    lcb = float(np.quantile(boot, alpha))
    ucb = float(np.quantile(boot, 1.0 - alpha))
    return mean, lcb, ucb


# --------------------------------------------------------------------------
# 7. End-to-end synthetic comparison
# --------------------------------------------------------------------------

def evaluate_policy(suite: BenchmarkSuite, split: str, seeds: Sequence[int],
                    mode: str = "bc_llm", leaked_ids: Optional[Set[str]] = None,
                    crc: Optional[ConformalRiskControl] = None,
                    shield: Optional[SafetyShield] = None,
                    voi: bool = True) -> Dict[str, Any]:
    tasks = getattr(suite, split)
    shield = shield or SafetyShield()
    llm = MockLLM(leaked_ids=leaked_ids)
    baseline = TemplatePolicy()
    gate = VOIGate()
    per_task_scores: List[float] = []
    unsafe_attempts = 0
    unsafe_blocked = 0
    llm_calls = 0
    deadline_misses = 0
    accepted_llm = 0
    accepted_fail = 0
    records = []
    for task in tasks:
        task_scores = []
        for seed in seeds:
            rng = random.Random(stable_hash(task.task_id, seed, "policy"))
            use_llm = mode in ("bc_llm", "llm_always", "llm_no_shield")
            if mode == "baseline":
                use_llm = False
            chosen_plan: Optional[Plan] = None
            if use_llm:
                if mode == "llm_always":
                    call = True
                elif mode == "bc_llm" and voi:
                    remaining = task.budget()
                    llm_p95 = 0.35 + 0.25 * task.complexity
                    evi = 0.55 * task.complexity + (0.25 if task.split in ("test", "ood") else 0.05)
                    token_cost = 0.6
                    call = gate.decide(remaining, llm_p95, evi, token_cost,
                                       has_cache=True) == "llm"
                else:
                    call = True
                if call:
                    llm_calls += 1
                raw_candidates = llm.propose(task, seed) if call else []
                feasible: List[Tuple[float, Plan]] = []
                for raw in raw_candidates:
                    pr = parse_plan(raw)
                    if not pr.ok:
                        continue
                    sr = shield.check(pr.plan, task)
                    if not sr.ok:
                        if sr.reason.startswith(("param_bound", "speed_cap", "fto")):
                            unsafe_attempts += 1
                            unsafe_blocked += 1
                        continue
                    if mode == "llm_no_shield":
                        feasible.append((1.0, pr.plan))
                    else:
                        sc = predict_fail_score(pr.plan, task, seed)
                        feasible.append((sc, pr.plan))
                if feasible:
                    feasible.sort(key=lambda x: x[0])
                    score, plan = feasible[0]
                    if mode == "bc_llm" and crc is not None and not crc.accept(score):
                        chosen_plan = None
                    else:
                        chosen_plan = plan
                        if mode == "bc_llm":
                            accepted_llm += 1
                if chosen_plan is None:
                    # fallback to template baseline (always available)
                    pr = parse_plan(baseline.plan(task)[0])
                    chosen_plan = pr.plan if pr.ok else None
                    llm_latency = 0.0
                else:
                    llm_latency = (0.35 + 0.25 * task.complexity) if call else 0.0
            else:
                pr = parse_plan(baseline.plan(task)[0])
                chosen_plan = pr.plan if pr.ok else None
                llm_latency = 0.0
            if chosen_plan is None:
                ok = 0.0
            else:
                res = simulate_execution(task, chosen_plan, seed, llm_latency=llm_latency)
                ok = 1.0 if res["success"] else 0.0
                if res["deadline_miss"]:
                    deadline_misses += 1
                if mode == "bc_llm" and ok == 0.0 and chosen_plan is not None:
                    pass
            task_scores.append(ok)
            per_task_scores.append(ok)
        records.append((task.task_id, float(np.mean(task_scores))))
    # accept-fail telemetry (approx): compute from recorded accepted plans separately not tracked here
    return {
        "split": split,
        "mode": mode,
        "n_tasks": len(tasks),
        "n_episodes": len(tasks) * len(seeds),
        "success_rate": round(float(np.mean(per_task_scores)), 3),
        "per_task": {tid: round(s, 3) for tid, s in records},
        "llm_call_rate": round(llm_calls / max(1, len(tasks) * len(seeds)), 3),
        "unsafe_attempts": unsafe_attempts,
        "unsafe_blocked": unsafe_blocked,
        "deadline_misses": deadline_misses,
    }


def run_self_check() -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    shield = SafetyShield()

    # ---- 1. Parse + shield on a canonical task ----
    suite_clean = build_suite(leaky=False)
    task0 = suite_clean.test[0]
    llm = MockLLM()
    raw = llm.propose(task0, seed=0)
    reasons = Counter()
    accepted = 0
    for item in raw:
        pr = parse_plan(item)
        if not pr.ok:
            reasons["parse:" + pr.reason] += 1
            continue
        sr = shield.check(pr.plan, task0)
        if sr.ok:
            accepted += 1
        else:
            reasons["shield:" + sr.reason.split(":")[0]] += 1
    out["shield_demo"] = {
        "n_candidates": len(raw),
        "accepted": accepted,
        "rejected_reasons": dict(reasons),
    }

    # ---- 2. Conformal risk control (in-distribution vs shifted) ----
    rng = random.Random(12345)

    def _collect_crc(tasks: Sequence[TaskSpec], n: int) -> Tuple[List[float], List[int]]:
        scores, fails = [], []
        for _ in range(n):
            t = rng.choice(list(tasks))
            seed = rng.randrange(10000)
            cand = MockLLM().propose(t, seed)[0]
            pr = parse_plan(cand)
            if not pr.ok:
                continue
            sr = shield.check(pr.plan, t)
            if not sr.ok:
                continue
            sc = predict_fail_score(pr.plan, t, seed)
            res = simulate_execution(t, pr.plan, seed)
            scores.append(sc)
            fails.append(1 if res["fail"] else 0)
        return scores, fails

    def _selective_metrics(scores: Sequence[float], fails: Sequence[int],
                           lam: float) -> Dict[str, float]:
        sc = np.asarray(scores); fl = np.asarray(fails)
        mask = sc <= lam + 1e-12
        n_acc = int(mask.sum())
        n_fail_acc = int((mask & (fl == 1)).sum())
        return {
            "n": int(len(sc)),
            "acceptance_rate": round(n_acc / max(1, len(sc)), 3),
            "unconditional_accepted_fail_risk": round(n_fail_acc / max(1, len(sc)), 4),
            "conditional_fail_among_accepted": round(n_fail_acc / max(1, n_acc), 4) if n_acc else 0.0,
        }

    # exchangeable calibration/evaluation on dev
    cal_scores, cal_fails = _collect_crc(suite_clean.dev, 600)
    crc = ConformalRiskControl(alpha=0.05)
    lam = crc.fit(cal_scores, cal_fails)
    eval_dev_scores, eval_dev_fails = _collect_crc(suite_clean.dev, 1200)
    # distribution shift: locked unseen test + OOD
    eval_ood_scores, eval_ood_fails = _collect_crc(suite_clean.test + suite_clean.ood, 1200)
    out["crc"] = {
        "alpha": 0.05,
        "calibration_n": len(cal_scores),
        "lambda_hat": round(float(lam), 4),
        "in_distribution_dev": _selective_metrics(eval_dev_scores, eval_dev_fails, lam),
        "shifted_test_ood": _selective_metrics(eval_ood_scores, eval_ood_fails, lam),
        "shift_alert": _selective_metrics(eval_ood_scores, eval_ood_fails, lam)[
            "unconditional_accepted_fail_risk"] > 0.05,
    }

    # ---- 3. VOI gate vs always-call ----
    gate = VOIGate()
    for label, remaining in [("tight", 0.55), ("slack", 2.5)]:
        always_calls, always_dl, gate_calls, gate_dl = 0, 0, 0, 0
        n_ep = 400
        for i in range(n_ep):
            llm_p95 = 0.8
            actual_lat = 0.45 + (0.35 if i % 5 == 0 else 0.0) + 0.05 * (i % 3)
            evi, cost = 0.8, 0.6
            always_calls += 1
            if actual_lat + 0.35 > remaining:
                always_dl += 1
            dec = gate.decide(remaining, llm_p95, evi, cost, has_cache=True)
            if dec == "llm":
                gate_calls += 1
                if actual_lat + 0.35 > remaining:
                    gate_dl += 1
        out[f"voi_{label}"] = {
            "always_call_rate": round(always_calls / n_ep, 3),
            "always_deadline_miss": round(always_dl / n_ep, 3),
            "gated_call_rate": round(gate_calls / n_ep, 3),
            "gated_deadline_miss": round(gate_dl / n_ep, 3),
        }

    # ---- 4. Anytime-valid e-process ----
    for label, mu in [("null", 0.0), ("alt", 0.28)]:
        alarms, det_steps = 0, []
        runs = 300
        for s in range(runs):
            ep = EProcess(lam=0.3, alpha=0.05)
            rng2 = random.Random(1000 + s)
            hit = False
            for t in range(250):
                d = float(np.clip(mu + rng2.gauss(0.0, 0.45), -1.0, 1.0))
                if ep.update(d):
                    hit = True
                    det_steps.append(t + 1)
                    break
            alarms += 1 if hit else 0
        out[f"eprocess_{label}"] = {
            "alarm_rate": round(alarms / runs, 3),
            "mean_detect_step": round(float(np.mean(det_steps)), 1) if det_steps else None,
        }

    # ---- 5. Contamination audit + Goodhart gap + LCB admission ----
    suite_leaky = build_suite(leaky=True)
    llm_outputs = {}
    for t in suite_clean.test:
        cands = MockLLM(leaked_ids={x.task_id for x in suite_leaky.test}).propose(t, 0)
        llm_outputs[t.task_id] = [str(c) for c in cands]
    out["contamination"] = {
        "clean_audit": contamination_audit(suite_clean, llm_outputs),
        "leaky_audit": contamination_audit(suite_leaky, llm_outputs),
    }
    seeds = list(range(12))
    bc_dev = evaluate_policy(suite_clean, "dev", seeds, mode="bc_llm", crc=crc, shield=shield)
    bc_test = evaluate_policy(suite_clean, "test", seeds, mode="bc_llm", crc=crc, shield=shield,
                              leaked_ids=set())
    base_test = evaluate_policy(suite_clean, "test", seeds, mode="baseline", shield=shield)
    base_dev = evaluate_policy(suite_clean, "dev", seeds, mode="baseline", shield=shield)
    bc_gap = bc_dev["success_rate"] - bc_test["success_rate"]
    base_gap = base_dev["success_rate"] - base_test["success_rate"]
    excess_gap = bc_gap - base_gap
    out["benchmark_clean"] = {
        "bc_dev_success": bc_dev["success_rate"],
        "bc_test_success": bc_test["success_rate"],
        "baseline_dev_success": base_dev["success_rate"],
        "baseline_test_success": base_test["success_rate"],
        "dev_test_gap_bc": round(bc_gap, 3),
        "dev_test_gap_baseline": round(base_gap, 3),
        "excess_goodhart_gap": round(excess_gap, 3),
        "goodhart_alarm": bool(excess_gap > 0.10),
        "llm_call_rate_bc": bc_test["llm_call_rate"],
        "deadline_misses_bc": bc_test["deadline_misses"],
        "unsafe_attempts_bc": bc_test["unsafe_attempts"],
        "unsafe_blocked_bc": bc_test["unsafe_blocked"],
    }
    # paired LCB (task-level diff bc - baseline)
    diffs = [bc_test["per_task"][tid] - base_test["per_task"][tid]
             for tid in bc_test["per_task"]]
    mean, lcb, ucb = paired_bootstrap_lcb(diffs, alpha=0.05)
    out["admission"] = {
        "paired_mean_diff": round(mean, 3),
        "lcb_95": round(lcb, 3),
        "ucb_95": round(ucb, 3),
        "admitted": bool(lcb >= 0.05),
        "delta_min": 0.05,
    }

    # leaked test scenario: inflated but blocked by audit
    leaked_ids = {t.task_id for t in suite_clean.test}
    bc_leak_test = evaluate_policy(suite_clean, "test", seeds, mode="bc_llm",
                                   crc=crc, shield=shield, leaked_ids=leaked_ids)
    out["benchmark_leaked"] = {
        "bc_test_success_if_leaked": bc_leak_test["success_rate"],
        "audit_passed": out["contamination"]["leaky_audit"]["audit_passed"],
        "admitted": False if not out["contamination"]["leaky_audit"]["audit_passed"] else "n/a",
    }
    # simulator for a benchmark-overfit policy: dev tuned, test degrades
    overfit_dev, overfit_test = 1.0, 0.25
    overfit_excess = (overfit_dev - overfit_test) - (base_dev["success_rate"] - base_test["success_rate"])
    out["goodhart_simulated_overfit"] = {
        "dev_success": overfit_dev,
        "test_success": overfit_test,
        "excess_gap": round(overfit_excess, 3),
        "alarm": bool(overfit_excess > 0.10),
    }
    return out


def main() -> None:
    res = run_self_check()
    print("=" * 72)
    print("BC-LLM-EMBC synthetic self-check")
    print("=" * 72)
    for section in ["shield_demo", "crc", "voi_tight", "voi_slack",
                    "eprocess_null", "eprocess_alt", "contamination",
                    "benchmark_clean", "admission", "benchmark_leaked",
                    "goodhart_simulated_overfit"]:
        print(f"\n[{section}]")
        val = res[section]
        if isinstance(val, dict):
            for k, v in val.items():
                print(f"  {k}: {v}")
        else:
            print(" ", val)
    print("=" * 72)


if __name__ == "__main__":
    main()
