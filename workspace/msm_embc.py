"""MSM-EMBC: Multimodal-Model Semantic Middleware for Embodied Behavioral Control.

Synthetic self-check for three middleware mechanisms:
  (1) typed multimodal belief bus + calibrated grounding gate
  (2) safety-scoped semantic cache with re-grounding
  (3) deadline-aware escalation router with warm prefetch
Run: PYTHONPATH=.pylibs python msm_embc.py
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any, Set
import math
import numpy as np

# ============================================================
# 0. Event / channel / latency models
# ============================================================
EVENTS = ["reach_target", "grasp_success", "carry_complete",
          "place_ok", "handoff_complete", "release_ok"]
CRITICAL = {"grasp_success", "place_ok", "handoff_complete", "release_ok"}

EVENT_LOCAL_CHANNELS: Dict[str, List[str]] = {
    "reach_target": ["vision", "range_rule"],
    "grasp_success": ["force", "vision"],
    "carry_complete": ["progress_rule", "grounding"],
    "place_ok": ["force", "vision"],
    "handoff_complete": ["gesture", "grounding"],
    "release_ok": ["force", "vision"],
}
SENS: Dict[str, Dict[str, float]] = {
    "reach_target": {"vision": 0.93, "range_rule": 0.88},
    "grasp_success": {"force": 0.95, "vision": 0.92},
    "carry_complete": {"progress_rule": 0.80, "grounding": 0.95},
    "place_ok": {"force": 0.95, "vision": 0.93},
    "handoff_complete": {"gesture": 0.90, "grounding": 0.95},
    "release_ok": {"force": 0.94, "vision": 0.92},
}
SYMBOLIC_CHANNELS: Set[str] = {"vision", "force", "gesture",
                               "range_rule", "progress_rule"}
PHYSICAL_CHANNELS: Set[str] = {"vision", "force", "gesture"}
FP: Dict[str, float] = {
    "vision": 0.035, "force": 0.012, "gesture": 0.030,
    "range_rule": 0.040, "progress_rule": 0.040, "grounding": 0.020,
}

MLLM_PARAMS = {
    "large": {"acc": 0.95, "wrong": 0.03, "hall_yes": 0.10, "hall_wrong": 0.05},
    "small": {"acc": 0.84, "wrong": 0.08, "hall_yes": 0.14, "hall_wrong": 0.07},
}

LAT_PARAMS = {
    "LAN": {"sensor": (math.log(0.012), 0.35),
            "large": (math.log(0.090), 0.55),
            "small": (math.log(0.035), 0.45)},
    "WiFi": {"sensor": (math.log(0.045), 0.45),
             "large": (math.log(0.250), 0.60),
             "small": (math.log(0.080), 0.55)},
    "Congested": {"sensor": (math.log(0.120), 0.50),
                  "large": (math.log(0.550), 0.75),
                  "small": (math.log(0.100), 0.55)},
}
WARM_FACTOR = 0.55
Z99 = 2.326
STAGE_DEADLINE = 0.80
T_TRUE_MAX = 0.30


def sample_latency(rng: np.random.Generator, profile: str,
                   source: str, warm: float = 1.0) -> float:
    mu, sigma = LAT_PARAMS[profile][source]
    return float(rng.lognormal(mu, sigma) * warm)


def q99(profile: str, source: str, warm: float = 1.0) -> float:
    mu, sigma = LAT_PARAMS[profile][source]
    return float(math.exp(mu + Z99 * sigma) * warm)


def sample_confidence(rng: np.random.Generator, kind: str) -> float:
    if kind == "true":
        return float(0.72 + 0.27 * rng.beta(8.0, 1.0))
    return float(0.55 + 0.40 * rng.beta(2.5, 2.5))


def mllm_proposal(rng: np.random.Generator, model: str, is_true: bool,
                  expected: str, others: List[str]) -> Tuple[Optional[str], float]:
    p = MLLM_PARAMS[model]
    if is_true:
        r = rng.random()
        if r < p["acc"]:
            return expected, sample_confidence(rng, "true")
        if r < p["acc"] + p["wrong"]:
            return str(rng.choice(others)), float(rng.uniform(0.60, 0.95))
        return None, 0.0
    r = rng.random()
    if r < p["hall_yes"]:
        return expected, sample_confidence(rng, "hall")
    if r < p["hall_yes"] + p["hall_wrong"]:
        return str(rng.choice(others)), float(rng.uniform(0.55, 0.90))
    return None, 0.0


# ============================================================
# 1. Typed belief bus + grounding gate
# ============================================================
@dataclass
class TypedMessage:
    channel: str
    event: str
    confidence: float
    timestamp: float
    provenance: str = "sensor"
    schema_ok: bool = True


class TypedBeliefBus:
    """Typed, timestamped, entity-resolved multimodal belief bus."""

    def __init__(self, allowed_events: Set[str], ttl: float = 1.0):
        self.allowed = set(allowed_events)
        self.ttl = ttl
        self.messages: List[TypedMessage] = []
        self.rejected_schema = 0
        self.entity_alias: Dict[str, str] = {}

    def publish(self, msg: TypedMessage, now: float) -> bool:
        ok = (msg.event in self.allowed
              and 0.0 <= msg.confidence <= 1.0
              and msg.timestamp <= now + 1e-9)
        msg.schema_ok = ok
        if not ok:
            self.rejected_schema += 1
            return False
        msg.event = self.entity_alias.get(msg.event, msg.event)
        self.messages.append(msg)
        self.messages = [m for m in self.messages
                         if now - m.timestamp <= self.ttl]
        return True

    def support(self, event: str) -> Tuple[float, Set[str]]:
        by_channel: Dict[str, float] = {}
        for m in self.messages:
            if m.event == event:
                by_channel[m.channel] = max(by_channel.get(m.channel, 0.0),
                                             m.confidence)
        return sum(by_channel.values()), set(by_channel.keys())


class GroundingGate:
    """Cross-modal grounding gate: MLLM alone never commits to the automaton."""

    def __init__(self, theta: float = 1.55):
        self.theta = theta

    @staticmethod
    def structural_ok(event: str, channels: Set[str]) -> bool:
        if len(channels) < 2 or not (channels - {"mllm"}):
            return False
        if event in CRITICAL and not (channels & PHYSICAL_CHANNELS):
            return False
        return True

    def score(self, bus: TypedBeliefBus, event: str) -> Tuple[float, Set[str]]:
        total, channels = bus.support(event)
        if "mllm" not in channels:
            return total, channels
        total_non_mllm = 0.0
        for m in bus.messages:
            if m.event == event and m.channel != "mllm":
                total_non_mllm = max(total_non_mllm, m.confidence)
        if total_non_mllm <= 0.0:
            return 0.0, channels  # MLLM-only support is inadmissible
        return total, channels

    def admit(self, bus: TypedBeliefBus, event: str) -> Tuple[bool, float, Set[str]]:
        score, channels = self.score(bus, event)
        ok = (self.structural_ok(event, channels) and score >= self.theta)
        return ok, score, channels

    def calibrate(self, positives: List[float], negatives: List[float],
                  alpha: float = 0.005, n_negative_total: int = 20000) -> float:
        """Pick the lowest theta with overall empirical FPR <= alpha.

        `negatives` holds scores of structurally-admissible negative samples;
        all other negatives are rejected by structure and contribute 0 to FPR.
        """
        if not negatives:
            self.theta = 0.0
            return self.theta
        allowed = int(math.floor(alpha * n_negative_total))
        neg = np.sort(np.asarray(negatives, dtype=float))[::-1]
        if allowed >= len(neg):
            self.theta = 0.0
        else:
            self.theta = float(neg[allowed] + 1e-6)
        return self.theta


def _collect_gate_scores(rng: np.random.Generator, n: int = 20000
                         ) -> Tuple[List[float], List[float], List[float], List[float]]:
    """Monte Carlo calibration set for the grounding gate.

    Scores are collected only on structurally admissible evidence (>=2 independent
    channels, physical witness for critical events). Overall false-commit rate is
    structural_pass_rate * conditional_FPR, so this is conservative.
    """
    pos, neg = [], []
    pos_struct, neg_struct = 0, 0
    for _ in range(n):
        event = str(rng.choice(EVENTS))
        local_ch = EVENT_LOCAL_CHANNELS[event]

        def _sample(is_true: bool) -> Tuple[float, bool]:
            bus = TypedBeliefBus(set(EVENTS))
            for ch in local_ch:
                if is_true:
                    if rng.random() < SENS[event][ch]:
                        bus.publish(TypedMessage(
                            ch, event, float(rng.uniform(0.84, 0.98)), 0.0), 0.0)
                else:
                    if rng.random() < FP[ch]:
                        bus.publish(TypedMessage(
                            ch, event, float(rng.uniform(0.72, 0.95)), 0.0),
                            0.0)
            if is_true:
                if rng.random() < MLLM_PARAMS["large"]["acc"]:
                    bus.publish(TypedMessage(
                        "mllm", event, sample_confidence(rng, "true"),
                        0.0, "mllm"), 0.0)
            else:
                if rng.random() < MLLM_PARAMS["large"]["hall_yes"]:
                    bus.publish(TypedMessage(
                        "mllm", event, sample_confidence(rng, "hall"),
                        0.0, "mllm"), 0.0)
            s, chs = bus.support(event)
            if "mllm" in chs:
                local_max = max([m.confidence for m in bus.messages
                                 if m.channel != "mllm"] or [0.0])
                if local_max <= 0.0:
                    s = 0.0
            return s, GroundingGate.structural_ok(event, chs)

        s, ok = _sample(True)
        if ok:
            pos.append(s)
            pos_struct += 1
        s, ok = _sample(False)
        if ok:
            neg.append(s)
            neg_struct += 1
    return pos, neg, [pos_struct / n], [neg_struct / n]


# ============================================================
# 2. Semantic cache with validity scope and re-grounding
# ============================================================
@dataclass
class CacheEntry:
    answer: str
    embedding: np.ndarray
    created_at: float
    ttl: float
    safety_critical: bool


class SemanticCache:
    def __init__(self, eps: float = 0.35, ttl: float = 6.0):
        self.eps = eps
        self.ttl = ttl
        self.store: Dict[Any, CacheEntry] = {}
        self.hits = 0
        self.misses = 0
        self.stale_rejected = 0
        self.reground_calls = 0

    @staticmethod
    def key(intent: str, obj_id: str) -> Tuple[str, str]:
        return intent, obj_id

    def get(self, intent: str, obj_id: str, emb: np.ndarray, now: float,
            safety_critical: bool = False,
            reground_answer: Optional[str] = None) -> Optional[str]:
        k = self.key(intent, obj_id)
        e = self.store.get(k)
        if e is None:
            self.misses += 1
            return None
        if now - e.created_at > self.ttl:
            self.misses += 1
            del self.store[k]
            return None
        if float(np.linalg.norm(emb - e.embedding)) > self.eps:
            self.stale_rejected += 1
            self.misses += 1
            del self.store[k]
            return None
        if safety_critical:
            self.reground_calls += 1
            if reground_answer is None or reground_answer != e.answer:
                self.stale_rejected += 1
                self.misses += 1
                del self.store[k]
                return None
        self.hits += 1
        return e.answer

    def put(self, intent: str, obj_id: str, emb: np.ndarray, answer: str,
            now: float, ttl: float, safety_critical: bool = False) -> None:
        self.store[self.key(intent, obj_id)] = CacheEntry(
            answer, np.asarray(emb, dtype=float).copy(), now, ttl,
            safety_critical)


# ============================================================
# 3. Deadline-aware escalation router
# ============================================================
@dataclass
class SourceSpec:
    mu: float
    sigma: float
    cost: float
    err: float

    def q99(self) -> float:
        return float(math.exp(self.mu + Z99 * self.sigma))

    def sample(self, rng: np.random.Generator) -> float:
        return float(rng.lognormal(self.mu, self.sigma))


def router_sources() -> Dict[str, Dict[str, SourceSpec]]:
    return {
        "LAN": {
            "local": SourceSpec(math.log(0.015), 0.35, 0.3, 0.15),
            "small": SourceSpec(math.log(0.040), 0.45, 1.5, 0.08),
            "large": SourceSpec(math.log(0.100), 0.55, 4.0, 0.02),
            "human": SourceSpec(math.log(1.200), 0.20, 6.0, 0.005),
        },
        "WiFi": {
            "local": SourceSpec(math.log(0.050), 0.45, 0.3, 0.16),
            "small": SourceSpec(math.log(0.100), 0.55, 1.5, 0.09),
            "large": SourceSpec(math.log(0.300), 0.65, 4.0, 0.025),
            "human": SourceSpec(math.log(1.200), 0.20, 6.0, 0.005),
        },
        "Congested": {
            "local": SourceSpec(math.log(0.100), 0.45, 0.3, 0.18),
            "small": SourceSpec(math.log(0.200), 0.60, 1.5, 0.10),
            "large": SourceSpec(math.log(0.650), 0.80, 4.0, 0.03),
            "human": SourceSpec(math.log(1.200), 0.20, 6.0, 0.005),
        },
    }


class DeadlineRouter:
    def __init__(self, sources: Dict[str, SourceSpec], margin: float = 0.02):
        self.sources = sources
        self.margin = margin

    def choose(self, deadline: float, criticality: int) -> str:
        err_weight = 200.0 if criticality else 20.0
        best: Optional[Tuple[float, str]] = None
        for name, sp in self.sources.items():
            if sp.q99() + self.margin <= deadline:
                score = sp.cost + err_weight * sp.err
                if best is None or score < best[0]:
                    best = (score, name)
        return "abstain" if best is None else best[1]


# ============================================================
# 4. Experiment 1: grounding-gate admission benchmark
# ============================================================
def _stage_direct(rng, profile, event, method):
    t_true = float(rng.uniform(0.0, T_TRUE_MAX))
    others = [e for e in EVENTS if e != event]
    threshold = 0.80 if method == "schema_threshold" else 0.0
    poll_times = [0.02 + 0.16 * i for i in range(6)]
    arrivals = []
    for pt in poll_times:
        lat = sample_latency(rng, profile, "large")
        is_true = pt >= t_true
        if not is_true:
            # pre-event poll: hallucination distribution
            if rng.random() < MLLM_PARAMS["large"]["hall_yes"]:
                proposal, conf = event, sample_confidence(rng, "hall")
            elif rng.random() < MLLM_PARAMS["large"]["hall_wrong"]:
                proposal, conf = str(rng.choice(others)), float(rng.uniform(0.55, 0.9))
            else:
                proposal, conf = None, 0.0
        else:
            proposal, conf = mllm_proposal(rng, "large", True, event, others)
        arrivals.append((pt + lat, proposal, conf))
    arrivals.sort(key=lambda x: x[0])
    calls = len(poll_times)
    for arr, proposal, conf in arrivals:
        if arr > STAGE_DEADLINE:
            continue
        if proposal is None or conf < threshold:
            continue
        if proposal != event:
            return {"success": False, "premature": arr < t_true,
                    "wrong_commit": True, "timeout": False,
                    "latency": max(0.0, arr - t_true), "calls": calls}
        if arr < t_true:
            return {"success": False, "premature": True,
                    "wrong_commit": False, "timeout": False,
                    "latency": 0.0, "calls": calls}
        return {"success": True, "premature": False,
                "wrong_commit": False, "timeout": False,
                "latency": arr - t_true, "calls": calls}
    return {"success": False, "premature": False, "wrong_commit": False,
            "timeout": True, "latency": 0.0, "calls": calls}


def _stage_symbolic(rng, profile, event):
    t_true = float(rng.uniform(0.0, T_TRUE_MAX))
    arrivals = []
    for ch in [c for c in EVENT_LOCAL_CHANNELS[event]
               if c in SYMBOLIC_CHANNELS]:
        if rng.random() < FP[ch]:
            arrivals.append((0.02 + sample_latency(rng, profile, "sensor"),
                             ch, float(rng.uniform(0.72, 0.95))))
        if rng.random() < SENS[event][ch]:
            arrivals.append((t_true + sample_latency(rng, profile, "sensor"),
                             ch, float(rng.uniform(0.84, 0.98))))
    arrivals.sort(key=lambda x: x[0])
    for arr, ch, conf in arrivals:
        if arr > STAGE_DEADLINE:
            continue
        if conf < 0.60:
            continue
        if arr < t_true:
            return {"success": False, "premature": True,
                    "wrong_commit": False, "timeout": False,
                    "latency": 0.0, "calls": 0}
        return {"success": True, "premature": False,
                "wrong_commit": False, "timeout": False,
                "latency": arr - t_true, "calls": 0}
    return {"success": False, "premature": False, "wrong_commit": False,
            "timeout": True, "latency": 0.0, "calls": 0}


def _stage_gate(rng, profile, event, gate: GroundingGate,
                use_router: bool) -> Dict[str, Any]:
    t_true = float(rng.uniform(0.0, T_TRUE_MAX))
    others = [e for e in EVENTS if e != event]
    arrivals: List[Tuple[float, TypedMessage]] = []
    local_times = []
    for ch in EVENT_LOCAL_CHANNELS[event]:
        if rng.random() < FP[ch]:
            arr = 0.02 + sample_latency(rng, profile, "sensor")
            arrivals.append((arr, TypedMessage(
                ch, event, float(rng.uniform(0.72, 0.95)), arr)))
            local_times.append(arr)
        if rng.random() < SENS[event][ch]:
            arr = t_true + sample_latency(rng, profile, "sensor")
            arrivals.append((arr, TypedMessage(
                ch, event, float(rng.uniform(0.84, 0.98)), arr)))
            local_times.append(arr)
    calls = 0
    tier_used = None
    if local_times:
        trig = min(local_times)
        is_true_query = trig >= t_true
        if use_router:
            remaining = STAGE_DEADLINE - trig
            if q99(profile, "large", WARM_FACTOR) + 0.02 <= remaining:
                tier = "large"
            elif q99(profile, "small", WARM_FACTOR) + 0.02 <= remaining:
                tier = "small"
            else:
                tier = None
            warm = WARM_FACTOR
        else:
            tier = "large"
            warm = 1.0
        if tier is not None:
            calls = 1
            tier_used = tier
            if is_true_query:
                proposal, conf = mllm_proposal(rng, tier, True, event, others)
            else:
                if rng.random() < MLLM_PARAMS[tier]["hall_yes"]:
                    proposal, conf = event, sample_confidence(rng, "hall")
                elif rng.random() < MLLM_PARAMS[tier]["hall_wrong"]:
                    proposal, conf = (str(rng.choice(others)),
                                      float(rng.uniform(0.55, 0.9)))
                else:
                    proposal, conf = None, 0.0
            if proposal is not None:
                lat = sample_latency(rng, profile, tier, warm=warm)
                arr = trig + lat
                arrivals.append((arr, TypedMessage(
                    "mllm", proposal, conf, arr, "mllm")))
    arrivals.sort(key=lambda x: x[0])
    bus = TypedBeliefBus(set(EVENTS))
    for arr, msg in arrivals:
        if arr > STAGE_DEADLINE:
            break
        bus.publish(msg, arr)
        ok, _, _ = gate.admit(bus, event)
        if ok:
            if arr < t_true:
                return {"success": False, "premature": True,
                        "wrong_commit": False, "timeout": False,
                        "latency": 0.0, "calls": calls, "tier": tier_used}
            return {"success": True, "premature": False,
                    "wrong_commit": False, "timeout": False,
                    "latency": arr - t_true, "calls": calls, "tier": tier_used}
    return {"success": False, "premature": False, "wrong_commit": False,
            "timeout": True, "latency": 0.0, "calls": calls, "tier": tier_used}


def _run_method(method: str, profile: str, episodes: int, gate: GroundingGate,
                seed: int = 7) -> Dict[str, Any]:
    rng = np.random.default_rng(seed)
    stats = {"episodes": episodes, "episode_success": 0,
             "stages": 0, "stage_success": 0, "premature": 0,
             "wrong_commit": 0, "timeout": 0, "latency_sum": 0.0,
             "latency_n": 0, "calls_sum": 0, "tier_small": 0,
             "tier_large": 0, "tier_none": 0}
    for _ in range(episodes):
        ok_ep = True
        for event in EVENTS:
            stats["stages"] += 1
            if method == "direct_mllm":
                r = _stage_direct(rng, profile, event, "direct")
            elif method == "schema_threshold":
                r = _stage_direct(rng, profile, event, "schema_threshold")
            elif method == "symbolic_only":
                r = _stage_symbolic(rng, profile, event)
            elif method == "m3w_gate":
                r = _stage_gate(rng, profile, event, gate, use_router=False)
            elif method == "m3w_full":
                r = _stage_gate(rng, profile, event, gate, use_router=True)
            else:
                raise ValueError(method)
            stats["premature"] += int(r["premature"])
            stats["wrong_commit"] += int(r["wrong_commit"])
            stats["timeout"] += int(r["timeout"])
            stats["calls_sum"] += int(r["calls"])
            if r["success"]:
                stats["stage_success"] += 1
                stats["latency_sum"] += r["latency"]
                stats["latency_n"] += 1
            else:
                ok_ep = False
            if method in ("m3w_gate", "m3w_full"):
                tier = r.get("tier")
                if tier == "small":
                    stats["tier_small"] += 1
                elif tier == "large":
                    stats["tier_large"] += 1
                elif tier is None:
                    stats["tier_none"] += 1
        stats["episode_success"] += int(ok_ep)
    n_st = max(1, stats["stages"])
    return {
        "completion": stats["episode_success"] / episodes,
        "stage_success": stats["stage_success"] / n_st,
        "premature_rate": stats["premature"] / n_st,
        "wrong_rate": stats["wrong_commit"] / n_st,
        "timeout_rate": stats["timeout"] / n_st,
        "mean_latency": (stats["latency_sum"] / max(1, stats["latency_n"])),
        "calls_per_episode": stats["calls_sum"] / episodes,
        "tier_large": stats["tier_large"],
        "tier_small": stats["tier_small"],
        "tier_none": stats["tier_none"],
    }


# ============================================================
# 5. Experiment 2: semantic cache coherence and call savings
# ============================================================
def run_cache_experiment(n_queries: int = 1200, seed: int = 11
                         ) -> Dict[str, Dict[str, float]]:
    rng = np.random.default_rng(seed)
    objects = [f"obj_{i}" for i in range(8)]
    answers = {o: ("fragile" if i % 2 == 0 else "robust")
               for i, o in enumerate(objects)}
    embeddings = {o: rng.normal(0, 1, size=6) for o in objects}
    for o in objects:
        embeddings[o] = embeddings[o] / np.linalg.norm(embeddings[o])
    flip_prob = 0.22
    intent = "object_fragility"
    methods = ["no_cache", "naive_cache", "safe_cache"]
    res = {m: {"calls": 0, "correct": 0, "wrong_critical": 0,
               "critical": 0, "hits": 0, "stale_rejected": 0,
               "reground": 0, "cache_served_critical": 0,
               "cache_wrong_critical": 0} for m in methods}
    caches = {m: SemanticCache(eps=0.35, ttl=6.0) for m in methods}
    for t in range(n_queries):
        obj = str(rng.choice(objects))
        critical = bool(rng.random() < 0.5)
        # scene drift: flip attribute + move embedding
        if rng.random() < flip_prob:
            answers[obj] = ("robust" if answers[obj] == "fragile" else "fragile")
            new_dir = rng.normal(0, 1, size=6)
            new_dir = new_dir / np.linalg.norm(new_dir)
            embeddings[obj] = 0.2 * embeddings[obj] + 1.4 * new_dir
            embeddings[obj] = embeddings[obj] / np.linalg.norm(embeddings[obj])
        obs_emb = embeddings[obj] + rng.normal(0, 0.04, size=6)
        truth = answers[obj]
        # cheap perception detector (for re-grounding on critical queries)
        det_correct = rng.random() < 0.88
        reground_ans = truth if det_correct else (
            "robust" if truth == "fragile" else "fragile")
        for m in methods:
            c = caches[m]
            if m == "no_cache":
                cached = None
            elif m == "naive_cache":
                cached = c.get(intent, obj, obs_emb, t,
                               safety_critical=False)
            else:
                cached = c.get(intent, obj, obs_emb, t,
                               safety_critical=critical,
                               reground_answer=reground_ans if critical else None)
            if cached is None:
                # call MLLM
                res[m]["calls"] += 1
                ans = truth if rng.random() < 0.92 else (
                    "robust" if truth == "fragile" else "fragile")
                if m != "no_cache":
                    c.put(intent, obj, obs_emb, ans, t, ttl=6.0,
                          safety_critical=critical)
            else:
                ans = cached
                res[m]["hits"] += 1
                if critical:
                    res[m]["cache_served_critical"] += 1
                    if ans != truth:
                        res[m]["cache_wrong_critical"] += 1
            if ans == truth:
                res[m]["correct"] += 1
            if critical:
                res[m]["critical"] += 1
                if ans != truth:
                    res[m]["wrong_critical"] += 1
    out = {}
    for m in methods:
        r = res[m]
        out[m] = {
            "calls": r["calls"],
            "call_reduction": 1.0 - r["calls"] / n_queries,
            "accuracy": r["correct"] / n_queries,
            "critical_wrong_rate": r["wrong_critical"] / max(1, r["critical"]),
            "cache_wrong_rate": (r["cache_wrong_critical"]
                                 / max(1, r["cache_served_critical"])),
            "cache_served": r["cache_served_critical"],
            "hits": r["hits"],
            "stale_rejected": caches[m].stale_rejected,
            "reground_calls": caches[m].reground_calls,
        }
    return out


# ============================================================
# 6. Experiment 3: deadline-aware escalation router
# ============================================================
def run_router_experiment(n_queries: int = 1600, seed: int = 13
                          ) -> Dict[str, Dict[str, Dict[str, float]]]:
    rng = np.random.default_rng(seed)
    deadlines = np.array([0.25, 0.40, 1.00, 2.50, 6.00])
    out: Dict[str, Dict[str, Dict[str, float]]] = {}
    for profile, sources in router_sources().items():
        router = DeadlineRouter(sources)
        prof_res: Dict[str, Dict[str, float]] = {}
        queries = []
        for _ in range(n_queries):
            d = float(rng.choice(deadlines))
            crit = int(rng.random() < 0.4)
            queries.append((d, crit))
        methods = ["always_large", "always_small", "always_local",
                   "large_or_abstain", "m3w_router"]
        for method in methods:
            calls = 0
            misses = 0
            wrong = 0
            abstain = 0
            coverage = 0
            cost_sum = 0.0
            loss_sum = 0.0
            for d, crit in queries:
                if method == "always_large":
                    choice = "large"
                elif method == "always_small":
                    choice = "small"
                elif method == "always_local":
                    choice = "local"
                elif method == "large_or_abstain":
                    choice = ("large" if sources["large"].q99() + 0.02 <= d
                              else "abstain")
                else:
                    choice = router.choose(d, crit)
                if choice == "abstain":
                    abstain += 1
                    cost_sum += 0.05
                    loss_sum += 0.05
                    continue
                coverage += 1
                calls += 1
                sp = sources[choice]
                lat = sp.sample(rng)
                cost_sum += sp.cost
                miss = lat > d
                err = rng.random() < sp.err
                misses += int(miss)
                wrong += int(err)
                err_w = 200.0 if crit else 20.0
                loss_sum += sp.cost + 50.0 * int(miss) + err_w * int(err)
            prof_res[method] = {
                "coverage": coverage / n_queries,
                "deadline_miss": misses / max(1, coverage),
                "error_rate": wrong / max(1, coverage),
                "avg_cost": cost_sum / n_queries,
                "expected_loss": loss_sum / n_queries,
                "abstain_rate": abstain / n_queries,
                "calls": calls,
            }
        out[profile] = prof_res
    return out


# ============================================================
# 7. Demo / self-check output
# ============================================================
def demo() -> None:
    print("=" * 78)
    print("[1] 校准 Grounding Gate（20000 个正/负样本，总体 FPR<=0.005）")
    rng = np.random.default_rng(0)
    n_cal = 20000
    pos, neg, pos_ok0, neg_ok0 = _collect_gate_scores(rng, n=n_cal)
    gate = GroundingGate()
    theta = gate.calibrate(pos, neg, alpha=0.005, n_negative_total=n_cal)
    neg_arr = np.asarray(neg)
    pos_arr = np.asarray(pos)
    cond_fpr = float(np.mean(neg_arr >= theta)) if len(neg_arr) else 0.0
    cond_tpr = float(np.mean(pos_arr >= theta)) if len(pos_arr) else 0.0
    overall_fpr = float(np.sum(neg_arr >= theta) / n_cal)
    print(f"  theta   = {theta:.3f}")
    print(f"  条件 FPR = {cond_fpr:.4f}, 条件 TPR = {cond_tpr:.3f}, "
          f"总体 FPR = {overall_fpr:.5f} (目标 <=0.005)")
    print(f"  结构可入率: pos={pos_ok0[0]:.3f}, neg={neg_ok0[0]:.4f}")

    print("=" * 78)
    print("[2] 事件准入基准：5 种方法 × 3 个延迟档位（每档 260 episodes）")
    methods = ["direct_mllm", "schema_threshold", "symbolic_only",
               "m3w_gate", "m3w_full"]
    for profile in ("LAN", "WiFi", "Congested"):
        print(f"  --- {profile} ---")
        print(f"  {'method':<18s} {'completion':>10s} {'premature':>9s} "
              f"{'timeout':>8s} {'lat(ms)':>8s} {'calls/ep':>8s} {'tiers(L/S)'}")
        for m in methods:
            r = _run_method(m, profile, 260, gate, seed=101)
            tiers = ""
            if m in ("m3w_gate", "m3w_full"):
                tiers = f"{r['tier_large']}/{r['tier_small']}/{r['tier_none']}"
            print(f"  {m:<18s} {r['completion']:>10.3f} "
                  f"{r['premature_rate']:>9.4f} {r['timeout_rate']:>8.4f} "
                  f"{1000*r['mean_latency']:>8.1f} {r['calls_per_episode']:>8.2f} {tiers}")

    print("=" * 78)
    print("[3] 语义缓存：1200 次对象属性查询，22% 场景翻转（含 safety-critical 重接地）")
    cache_res = run_cache_experiment()
    print(f"  {'method':<14s} {'calls':>6s} {'reduction':>10s} "
          f"{'accuracy':>9s} {'crit_wrong':>10s} {'cache_wrong':>11s} "
          f"{'stale_rej':>9s} {'reground':>8s}")
    for m, r in cache_res.items():
        print(f"  {m:<14s} {r['calls']:>6d} {r['call_reduction']*100:>9.1f}% "
              f"{r['accuracy']:>9.3f} {r['critical_wrong_rate']:>10.4f} "
              f"{r['cache_wrong_rate']:>11.4f} "
              f"{r['stale_rejected']:>9d} {r['reground_calls']:>8d}")

    print("=" * 78)
    print("[4] 截止时间路由器：1600 次查询 × 4 截止时间 × 临界/非临界 × 3 延迟档位")
    router_res = run_router_experiment()
    for profile, methods_r in router_res.items():
        print(f"  --- {profile} ---")
        print(f"  {'method':<18s} {'coverage':>8s} {'d_miss':>7s} "
              f"{'err':>6s} {'cost/q':>7s} {'loss':>8s} {'abstain':>8s}")
        for m, r in methods_r.items():
            print(f"  {m:<18s} {r['coverage']:>8.3f} {r['deadline_miss']:>7.3f} "
                  f"{r['error_rate']:>6.3f} {r['avg_cost']:>7.2f} "
                  f"{r['expected_loss']:>8.2f} {r['abstain_rate']:>8.3f}")
    print("=" * 78)


if __name__ == "__main__":
    demo()
