from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any
from collections import defaultdict
import numpy as np

CHUNK_TYPES = ["approach", "grasp", "carry", "place", "handoff"]
COST_KEYS = ["energy", "time", "human", "compute", "switch", "retry", "safety"]


@dataclass
class Material:
    name: str
    kind: str
    energy: float
    risk: float
    fto: bool
    applies_to: set
    switch_cost: Dict[str, float] = field(default_factory=dict)

    def switch_to(self, other: "Material") -> float:
        return self.switch_cost.get(other.name, 0.5)


def build_materials() -> Dict[str, Material]:
    return {
        "soft": Material("soft", "gripper", 0.40, 0.20, True,
                         {"grasp", "carry", "place", "handoff"},
                         {"hard": 0.8, "low_imp": 0.3, "high_imp": 0.4}),
        "hard": Material("hard", "gripper", 0.60, 0.40, True,
                         {"grasp", "carry", "place", "handoff"},
                         {"soft": 0.8, "low_imp": 0.4, "high_imp": 0.3}),
        "magnetic": Material("magnetic", "gripper", 0.30, 0.30, False,
                             {"grasp", "carry", "place"},
                             {"soft": 0.6, "hard": 0.5}),
        "low_imp": Material("low_imp", "impedance", 0.30, 0.20, True,
                            {"grasp", "carry", "place", "handoff"},
                            {"soft": 0.3, "hard": 0.4, "high_imp": 0.5}),
        "high_imp": Material("high_imp", "impedance", 0.50, 0.30, True,
                             {"grasp", "carry", "place", "handoff"},
                             {"soft": 0.4, "hard": 0.3, "low_imp": 0.5}),
        "wheel": Material("wheel", "locomotion", 0.20, 0.10, True,
                          {"approach", "carry"}, {"leg": 0.6}),
        "leg": Material("leg", "locomotion", 0.70, 0.30, True,
                        {"approach", "carry"}, {"wheel": 0.6}),
    }


CHUNK_POOLS = {
    "approach": ["wheel", "leg"],
    "grasp": ["soft", "hard", "low_imp", "high_imp", "magnetic"],
    "carry": ["soft", "hard", "low_imp", "high_imp", "wheel", "leg"],
    "place": ["soft", "hard", "low_imp", "high_imp", "magnetic"],
    "handoff": ["soft", "hard", "low_imp", "high_imp"],
}

BASE_FAIL = {"approach": 0.06, "grasp": 0.22, "carry": 0.18,
             "place": 0.22, "handoff": 0.18}


def material_mult(chunk: str, mat: str, fragile: int, heavy: int,
                  rough: float) -> float:
    if chunk == "approach":
        if mat == "wheel":
            return 1.0 + 2.0 * rough
        return 1.0 + 0.6 * rough
    if chunk in ("grasp", "place", "handoff"):
        m = 1.0
        if mat == "soft":
            m *= 0.5 if fragile else 1.0
            m *= 1.6 if heavy else 1.0
        elif mat == "hard":
            m *= 1.9 if fragile else 1.0
            m *= 0.65 if heavy else 1.0
        elif mat == "magnetic":
            m *= 0.7
        elif mat == "low_imp":
            m *= 0.9 if fragile else 1.0
            m *= 1.2 if heavy else 1.0
        elif mat == "high_imp":
            m *= 1.25 if fragile else 1.0
            m *= 0.8 if heavy else 1.0
        return m
    if chunk == "carry":
        m = 1.0
        if mat == "soft":
            m *= 0.6 if fragile else 1.0
            m *= 1.5 if heavy else 1.0
        elif mat == "hard":
            m *= 1.7 if fragile else 1.0
            m *= 0.7 if heavy else 1.0
        elif mat == "magnetic":
            m *= 0.75
        elif mat == "low_imp":
            m *= 0.95 if fragile else 1.0
            m *= 1.15 if heavy else 1.0
        elif mat == "high_imp":
            m *= 1.2 if fragile else 1.0
            m *= 0.85 if heavy else 1.0
        elif mat == "wheel":
            m *= 1.0 + 1.6 * rough
        elif mat == "leg":
            m *= 1.0 + 0.5 * rough
        return m * (1.0 + 0.3 * rough)
    return 1.0


def failure_cause(chunk: str, mat: str, fragile: int, heavy: int,
                  rough: float) -> str:
    if chunk in ("grasp", "handoff") and fragile and mat in ("hard", "high_imp"):
        return f"{chunk}_fragile_breakage"
    if chunk in ("grasp", "handoff") and heavy and mat in ("soft", "low_imp"):
        return f"{chunk}_heavy_slip"
    if chunk == "carry" and rough > 0.4:
        return "carry_rough_instability"
    if chunk == "place" and fragile:
        return "place_fragile_drop"
    if chunk == "approach" and mat == "wheel" and rough > 0.5:
        return "approach_rough_stuck"
    return f"{chunk}_generic_failure"


@dataclass
class CostVector:
    energy: float = 0.0
    time: float = 0.0
    human: float = 0.0
    compute: float = 0.0
    switch: float = 0.0
    retry: float = 0.0
    safety: float = 0.0

    def array(self) -> np.ndarray:
        return np.array([getattr(self, k) for k in COST_KEYS], dtype=float)

    def __iadd__(self, other: "CostVector") -> "CostVector":
        for k in COST_KEYS:
            setattr(self, k, getattr(self, k) + getattr(other, k))
        return self


@dataclass
class PainPoint:
    signature: str
    chunk: str
    root_cause: str
    frequency: float
    avg_severity: float
    intensity: float


class PainMiner:
    """From episode logs -> ranked pain points + per-chunk exposure penalties."""

    def __init__(self, top_k: int = 4, decay: float = 0.98):
        self.top_k = top_k
        self.decay = decay
        self.counts: Dict[str, float] = defaultdict(float)
        self.sev_sum: Dict[str, float] = defaultdict(float)
        self.episodes = 0.0
        self.pain_points: List[PainPoint] = []
        self.chunk_weight: Dict[str, float] = defaultdict(float)
        self.cause_weight: Dict[str, float] = defaultdict(float)

    def update(self, episodes: List[Dict[str, Any]]) -> None:
        for ep in episodes:
            self.episodes += 1.0
            for rec in ep["log"]:
                self.counts[rec["cause"]] += 1.0
                self.sev_sum[rec["cause"]] += rec["severity"]
        for k in list(self.counts):
            self.counts[k] *= self.decay
            self.sev_sum[k] *= self.decay
        self.episodes *= self.decay
        self._rebuild()

    def _rebuild(self) -> None:
        denom = max(self.episodes, 1e-9)
        pps = []
        for sig, cnt in self.counts.items():
            if cnt < 1e-6:
                continue
            freq = cnt / denom
            sev = self.sev_sum[sig] / max(cnt, 1e-9)
            intensity = freq * (0.5 + sev)
            chunk = sig.split("_")[0]
            pps.append(PainPoint(sig, chunk, sig, freq, sev, intensity))
        pps.sort(key=lambda p: p.intensity, reverse=True)
        self.pain_points = pps[: self.top_k]
        self.chunk_weight.clear()
        self.cause_weight.clear()
        for pp in self.pain_points:
            self.chunk_weight[pp.chunk] += pp.intensity
            self.cause_weight[pp.signature] = pp.intensity
        norm = max(sum(self.chunk_weight.values()), 1e-9)
        for k in self.chunk_weight:
            self.chunk_weight[k] /= norm


class CostLedger:
    """Dual shadow prices + budget pacing for 7 cost channels."""

    def __init__(self, budgets: np.ndarray, lr: float = 0.08,
                 mu_min: float = 0.05, mu_max: float = 6.0):
        self.budgets = np.asarray(budgets, dtype=float)
        self.lr = lr
        self.mu_min = mu_min
        self.mu_max = mu_max
        self.mu = np.ones(len(COST_KEYS), dtype=float)
        self.running = np.zeros(len(COST_KEYS), dtype=float)
        self.t = 0.0

    def dual_update(self, cost: CostVector, average: bool = False) -> None:
        c = cost.array()
        if average:
            self.t += 1.0
            self.running += (c - self.running) / self.t
            err = self.running - self.budgets
        else:
            err = c - self.budgets
        self.mu = np.clip(self.mu + self.lr * err / np.maximum(self.budgets, 1e-6),
                          self.mu_min, self.mu_max)

    def paced_prices(self, progress: float) -> np.ndarray:
        pace = np.clip(progress, 1e-3, 1.0)
        # burn faster than pace => raise price on that channel
        extra = 1.0 + 0.6 * np.maximum(0.0, self.running / (self.budgets * pace + 1e-9) - 1.0)
        return self.mu * extra

    def reset_episode(self) -> None:
        self.running_ep = np.zeros(len(COST_KEYS), dtype=float)


@dataclass
class Action:
    ask: bool = False
    speed: str = "fast"
    materials: Dict[str, str] = field(default_factory=dict)
    retries: int = 1


def expected_failure(chunk: str, mat: str, rough: float,
                     p_fragile: float, p_heavy: float) -> float:
    total = 0.0
    for f in (0, 1):
        for h in (0, 1):
            w = (p_fragile if f else 1 - p_fragile) * (p_heavy if h else 1 - p_heavy)
            total += w * BASE_FAIL[chunk] * material_mult(chunk, mat, f, h, rough)
    return float(np.clip(total, 0.0, 1.0))


class PPACController:
    """Pain-point & Cost-Aware Controller (PC2-EMBC)."""

    def __init__(self, materials: Dict[str, Material], miner: PainMiner,
                 ledger: CostLedger, base_fail_price: float = 6.0,
                 pain_price: float = 9.0):
        self.materials = materials
        self.miner = miner
        self.ledger = ledger
        self.base_fail_price = base_fail_price
        self.pain_price = pain_price
        self.prev_mat: Optional[str] = None

    def _expected(self, chunk: str, mat: str, rough: float,
                  p_fragile: float, p_heavy: float) -> Tuple[float, float]:
        fail, pain = 0.0, 0.0
        for f in (0, 1):
            for h in (0, 1):
                w = (p_fragile if f else 1.0 - p_fragile) * \
                    (p_heavy if h else 1.0 - p_heavy)
                pf = BASE_FAIL[chunk] * material_mult(chunk, mat, f, h, rough)
                fail += w * pf
                cause = failure_cause(chunk, mat, f, h, rough)
                pain += w * pf * self.miner.cause_weight.get(cause, 0.0)
        return float(np.clip(fail, 0.0, 1.0)), pain

    def choose_material(self, chunk: str, rough: float, p_fragile: float,
                        p_heavy: float, mu: np.ndarray) -> str:
        best_name, best_val = None, float("inf")
        for name in CHUNK_POOLS[chunk]:
            mat = self.materials[name]
            if not mat.fto:
                continue
            pf, pain_exp = self._expected(chunk, name, rough, p_fragile, p_heavy)
            sw = self.prev_mat.switch_to(mat) if self.prev_mat else 0.0
            val = (mu[0] * mat.energy + mu[4] * sw
                   + self.base_fail_price * pf
                   + self.pain_price * pain_exp
                   + mu[6] * mat.risk * pf)
            if val < best_val:
                best_name, best_val = name, val
        return best_name or CHUNK_POOLS[chunk][0]

    def choose_speed(self, chunk: str, rough: float, p_fragile: float,
                     p_heavy: float, mu: np.ndarray, mat: str) -> str:
        pf, pain_exp = self._expected(chunk, mat, rough, p_fragile, p_heavy)
        gain = (self.base_fail_price * pf + self.pain_price * pain_exp) * 0.30
        cost = mu[1] * 0.12
        return "careful" if gain > cost else "fast"

    def should_ask(self, rough: float, mu: np.ndarray,
                   p_fragile: float = 0.35, p_heavy: float = 0.35) -> bool:
        # Value of information: expected failure/pain cost reduction from exact context
        gain = 0.0
        for chunk in ("grasp", "carry", "place", "handoff"):
            def score_belief(pf: float, ph: float) -> float:
                return min(
                    self.base_fail_price * self._expected(chunk, m, rough, pf, ph)[0]
                    + self.pain_price * self._expected(chunk, m, rough, pf, ph)[1]
                    for m in CHUNK_POOLS[chunk] if self.materials[m].fto)
            best_unk = score_belief(p_fragile, p_heavy)
            best_info = 0.0
            for f in (0, 1):
                for h in (0, 1):
                    w = (p_fragile if f else 1.0 - p_fragile) * \
                        (p_heavy if h else 1.0 - p_heavy)
                    best_info += w * score_belief(float(f), float(h))
            gain += best_unk - best_info
        gain *= 0.6  # info also reduces execution noise
        cost = mu[2] * 0.40 + mu[3] * 0.10
        return gain > cost * 1.2

    def plan(self, rough: float, mu: np.ndarray) -> Action:
        ask = self.should_ask(rough, mu)
        if ask:
            pf, ph = 0.5, 0.5  # placeholder until context revealed
        else:
            pf, ph = 0.35, 0.35
        mats = {}
        for chunk in CHUNK_TYPES:
            mats[chunk] = self.choose_material(chunk, rough, pf, ph, mu)
        return Action(ask=ask, materials=mats)


class FixedWeightBaseline:
    """Prior-round style: static weights, fixed ask rule, no pain mining."""

    def __init__(self, materials: Dict[str, Material]):
        self.materials = materials
        self.prev_mat: Optional[str] = None

    def plan(self, rough: float, mu: np.ndarray) -> Action:
        ask = rough > 0.35
        mats = {}
        for chunk in CHUNK_TYPES:
            best, best_cost = None, float("inf")
            for name in CHUNK_POOLS[chunk]:
                m = self.materials[name]
                if not m.fto:
                    continue
                sw = self.prev_mat.switch_to(m) if self.prev_mat else 0.0
                val = m.energy + 2.0 * m.risk + 0.5 * sw
                if val < best_cost:
                    best, best_cost = name, val
            mats[chunk] = best
        return Action(ask=ask, speed="fast", materials=mats)


def run_episode(policy, materials: Dict[str, Material], ledger: CostLedger,
                rng: np.random.Generator, world: Dict[str, Any],
                use_pain: bool = False) -> Dict[str, Any]:
    fragile = int(world["fragile"])
    heavy = int(world["heavy"])
    rough = float(world["rough"])
    mu = ledger.mu.copy()
    action = policy.plan(rough, mu)

    if action.ask:
        p_fragile = float(fragile)
        p_heavy = float(heavy)
    else:
        p_fragile = 0.35
        p_heavy = 0.35

    cost = CostVector()
    if action.ask:
        cost.human += 0.40
        cost.compute += 0.10

    success = True
    agents = getattr(policy, "miner", None)
    log = []
    prev_mat_obj = None
    n_switches = 0
    for chunk in CHUNK_TYPES:
        mat_name = action.materials[chunk]
        mat = materials[mat_name]
        cost.energy += mat.energy
        cost.time += 0.10
        if prev_mat_obj is not None and prev_mat_obj.name != mat_name:
            cost.switch += prev_mat_obj.switch_to(mat)
            n_switches += 1
        prev_mat_obj = mat

        speed = action.speed
        if isinstance(policy, PPACController):
            speed = policy.choose_speed(chunk, rough, p_fragile, p_heavy, mu, mat_name)
        if speed == "careful":
            cost.time += 0.12
            mult_speed = 0.70
        else:
            mult_speed = 1.0

        base_p = BASE_FAIL[chunk] * material_mult(chunk, mat_name, fragile, heavy, rough)
        if action.ask:
            base_p *= 0.6
        p_fail = float(np.clip(base_p * mult_speed, 0.0, 0.98))

        failed = rng.random() < p_fail
        if failed:
            # attempt retry
            retry_ok = True
            if action.retries > 0:
                cost.retry += 0.30 * action.retries
                cost.time += 0.10 * action.retries
                retry_p = p_fail * 0.6
                retry_ok = rng.random() >= retry_p
            if not retry_ok:
                success = False
                cause = failure_cause(chunk, mat_name, fragile, heavy, rough)
                sev = 0.3 + 0.4 * fragile + 0.2 * mat.risk
                cost.safety += sev
                log.append({"chunk": chunk, "material": mat_name,
                            "cause": cause, "severity": sev})
    ledger.running_ep = cost.array()
    if agents is not None:
        ledger.dual_update(cost, average=True)
    return {"success": success, "cost": cost, "log": log,
            "asks": int(action.ask), "switches": n_switches}


def make_worlds(n: int, seed: int) -> List[Dict[str, Any]]:
    rng = np.random.default_rng(seed)
    worlds = []
    for _ in range(n):
        worlds.append({
            "fragile": int(rng.random() < 0.45),
            "heavy": int(rng.random() < 0.45),
            "rough": float(np.clip(rng.normal(0.35, 0.22), 0.0, 1.0)),
        })
    return worlds


def summarize(results: List[Dict[str, Any]], budgets: np.ndarray) -> Dict[str, float]:
    n = max(len(results), 1)
    succ = sum(r["success"] for r in results) / n
    costs = np.mean(np.stack([r["cost"].array() for r in results]), axis=0)
    weighted = float(costs @ np.ones(len(COST_KEYS)))
    return {
        "success_rate": round(succ, 4),
        "score": round(100.0 * succ, 2),
        "total_cost": round(weighted, 3),
        "cost_per_success": round(weighted / max(succ, 1e-6), 3),
        "ask_rate": round(sum(r["asks"] for r in results) / n, 3),
        "switches": round(sum(r["switches"] for r in results) / n, 3),
        "pain_incidence": round(sum(len(r["log"]) for r in results) / n, 3),
        "costs": {k: round(float(v), 3) for k, v in zip(COST_KEYS, costs)},
    }


def demo() -> None:
    materials = build_materials()
    budgets = np.array([1.80, 1.00, 0.22, 0.12, 0.55, 0.50, 0.30])
    worlds = make_worlds(600, seed=7)
    train_worlds = worlds[:300]
    eval_worlds = worlds[300:]

    print("=" * 78)
    print("[1] Pain-point mining on fixed-weight warmup episodes")
    miner = PainMiner(top_k=4)
    rng = np.random.default_rng(11)
    ledger_warm = CostLedger(budgets)
    base = FixedWeightBaseline(materials)
    warm_logs = [run_episode(base, materials, ledger_warm, rng, w) for w in train_worlds]
    miner.update(warm_logs)
    for pp in miner.pain_points:
        print(f"  {pp.signature:<32s} freq={pp.frequency:.2f} "
              f"sev={pp.avg_severity:.2f} intensity={pp.intensity:.3f}")

    print("=" * 78)
    print("[2] Train dual shadow prices for PC2-EMBC")
    ledger = CostLedger(budgets)
    ctrl = PPACController(materials, miner, ledger)
    rng = np.random.default_rng(23)
    for i, w in enumerate(train_worlds):
        run_episode(ctrl, materials, ledger, rng, w)
    print("  learned mu:", {k: round(float(v), 3) for k, v in zip(COST_KEYS, ledger.mu)})

    print("=" * 78)
    print("[3] Evaluation: FixedWeight baseline vs PC2-EMBC")
    rng_b = np.random.default_rng(101)
    ledger_b = CostLedger(budgets)
    res_b = [run_episode(base, materials, ledger_b, rng_b, w) for w in eval_worlds]
    rng_c = np.random.default_rng(101)
    ledger_c = CostLedger(budgets)
    ledger_c.mu = ledger.mu.copy()
    res_c = [run_episode(ctrl, materials, ledger_c, rng_c, w) for w in eval_worlds]

    sb = summarize(res_b, budgets)
    sc = summarize(res_c, budgets)
    print(f"  baseline: score={sb['score']} success={sb['success_rate']} "
          f"cost={sb['total_cost']} c/succ={sb['cost_per_success']} "
          f"ask={sb['ask_rate']} switch={sb['switches']} pain={sb['pain_incidence']}")
    print(f"  PC2-EMBC: score={sc['score']} success={sc['success_rate']} "
          f"cost={sc['total_cost']} c/succ={sc['cost_per_success']} "
          f"ask={sc['ask_rate']} switch={sc['switches']} pain={sc['pain_incidence']}")
    print("  baseline costs:", sb["costs"])
    print("  PC2 costs:     ", sc["costs"])

    print("=" * 78)
    print("[4] Ablation: PC2 without pain prioritization (uniform chunk weights)")
    miner_flat = PainMiner(top_k=4)
    miner_flat.chunk_weight = defaultdict(float, {c: 0.25 for c in CHUNK_TYPES})
    mean_cw = float(np.mean(list(miner.cause_weight.values()))) if miner.cause_weight else 0.0
    miner_flat.cause_weight = defaultdict(float, {k: mean_cw for k in miner.cause_weight})
    ledger_a = CostLedger(budgets)
    ledger_a.mu = ledger.mu.copy()
    ctrl_flat = PPACController(materials, miner_flat, ledger_a)
    rng_a = np.random.default_rng(101)
    res_a = [run_episode(ctrl_flat, materials, ledger_a, rng_a, w)
             for w in eval_worlds]
    sa = summarize(res_a, budgets)
    print(f"  PC2 (flat pain): score={sa['score']} success={sa['success_rate']} "
          f"cost={sa['total_cost']} c/succ={sa['cost_per_success']} "
          f"ask={sa['ask_rate']} pain={sa['pain_incidence']}")
    print("=" * 78)


if __name__ == "__main__":
    demo()
