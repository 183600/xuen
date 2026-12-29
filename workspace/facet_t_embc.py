"""FACET-T: Factorized Adaptive Chunk Encoding for Transfer.

灵感词: 指令泛化 (instruction generalization) + 虚实迁移 (sim-to-real transfer).
承袭: 事件自动机 + 动作分块 + FTO 选材 + 人像调制 + 延迟/截止时间证书.

核心机制:
  1. 组合式指令解析: 未见指令 = 已见原子块 (kind/target/constraint) 的新组合;
     显式绑定约束槽, 避免整体哈希 embedding 的槽位错绑.
  2. 因子分解块编码: z_sem (指令语义因子) 与 z_dom (物理/延迟/噪声域因子)
     正交; 迁移只迁移 z_sem, 域适配只更新 z_dom, 保护未见过指令不被遗忘.
  3. 分块迁移证书: 用共形校准 + Lipschitz 安全裕度给出 gap 上界;
     只有 margin_sim >= U_gap 的块才允许零样本/适配后迁移.
  4. 覆盖加权最小探针: 真机探针按「对未见指令族的证书覆盖 / 风险」选择,
     一次域校准服务多类未见指令组合.
"""
from __future__ import annotations

import math
import random
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Set, Tuple


# ---------------------------------------------------------------------------
# 1. Compositional instruction grammar -> chunk programs
# ---------------------------------------------------------------------------

CONSTRAINTS = {"fragile", "hot", "heavy", "wet"}
KINDS = {"grasp", "carry", "place", "handoff", "release"}
DIFFICULTY = {"grasp": 0.34, "carry": 0.26, "place": 0.36, "handoff": 0.42,
              "release": 0.20}
CONSTRAINT_PENALTY = {"fragile": 0.16, "hot": 0.18, "heavy": 0.14, "wet": 0.10}


@dataclass(frozen=True)
class Atom:
    kind: str
    target: str
    constraints: Tuple[str, ...] = ()

    @property
    def difficulty(self) -> float:
        return DIFFICULTY.get(self.kind, 0.35) + sum(
            CONSTRAINT_PENALTY.get(c, 0.1) for c in self.constraints)


@dataclass
class ChunkProgram:
    atoms: List[Atom]
    raw: str = ""

    def difficulty(self) -> float:
        return sum(a.difficulty for a in self.atoms) / max(1, len(self.atoms))


def parse_instruction(text: str) -> Optional[ChunkProgram]:
    """Grammar: atom('->' atom)*; atom := kind '(' target (',' constraint)* ')'."""
    parts = [p.strip() for p in text.split("->") if p.strip()]
    if not parts:
        return None
    atoms: List[Atom] = []
    for p in parts:
        m = re.fullmatch(r"(\w+)\(([^)]*)\)", p)
        if not m:
            return None
        kind = m.group(1).strip().lower()
        if kind not in KINDS:
            return None
        args = [a.strip().lower() for a in m.group(2).split(",") if a.strip()]
        if not args:
            return None
        target = args[0]
        constraints = tuple(c for c in args[1:] if c in CONSTRAINTS)
        atoms.append(Atom(kind=kind, target=target, constraints=constraints))
    return ChunkProgram(atoms=atoms, raw=text)


def semantic_features(prog: ChunkProgram) -> Dict[str, float]:
    """Compositional bag-of-atoms: unseen recombination is additive, not OOV."""
    feats: Dict[str, float] = {}
    for a in prog.atoms:
        feats[f"kind:{a.kind}"] = feats.get(f"kind:{a.kind}", 0.0) + 1.0
        feats[f"target:{a.target}"] = feats.get(f"target:{a.target}", 0.0) + 0.7
        for c in a.constraints:
            # constraint is bound to the atom kind (slot binding), not floating globally
            key = f"slot:{a.kind}:{c}"
            feats[key] = feats.get(key, 0.0) + 1.3
    return feats


def cosine(a: Dict[str, float], b: Dict[str, float]) -> float:
    dot = sum(v * b.get(k, 0.0) for k, v in a.items())
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    return dot / (na * nb + 1e-9)


# ---------------------------------------------------------------------------
# 2. Encoders: flat hash baseline vs compositional semantic factor
# ---------------------------------------------------------------------------

class FlatHashEncoder:
    """Earlier-style holistic instruction hash embedding (no compositional parse)."""

    def __init__(self, dim: int = 64):
        self.dim = dim
        self.prototypes: List[Dict[str, float]] = []

    @staticmethod
    def _vec(text: str, dim: int) -> Dict[str, float]:
        rng = random.Random(stable_hash(text))
        return {str(i): rng.uniform(-1, 1) for i in range(dim)}

    def fit(self, train: Sequence[ChunkProgram]) -> "FlatHashEncoder":
        self.prototypes = [self._vec(p.raw, self.dim) for p in train]
        return self

    def encode(self, prog: ChunkProgram) -> Dict[str, float]:
        return self._vec(prog.raw, self.dim)

    def nearest_similarity(self, prog: ChunkProgram) -> float:
        code = self.encode(prog)
        if not self.prototypes:
            return 0.0
        return max(cosine(code, proto) for proto in self.prototypes)


class CompositionalEncoder:
    """z_sem: compositional instruction semantic factor; frozen during real adaptation."""

    def __init__(self):
        self.train_codes: List[Dict[str, float]] = []

    def fit(self, train: Sequence[ChunkProgram]) -> "CompositionalEncoder":
        self.train_codes = [semantic_features(p) for p in train]
        return self

    @staticmethod
    def encode(prog: ChunkProgram) -> Dict[str, float]:
        return semantic_features(prog)

    def nearest_similarity(self, prog: ChunkProgram) -> float:
        code = self.encode(prog)
        if not self.train_codes:
            return 0.0
        return max(cosine(code, c) for c in self.train_codes)

    @staticmethod
    def domain_correction(z_dom: float, eta: float = 2.5) -> Dict[str, float]:
        """Only domain factor changes under real data; semantic prototypes stay put."""
        return {
            "kind:grasp": eta * z_dom,
            "slot:grasp:fragile": -0.5 * eta * z_dom,
            "target:shelf": 0.25 * eta * z_dom,
        }

    @staticmethod
    def finetune_all_drift(prog: ChunkProgram, z_dom: float,
                           eta: float = 2.5) -> Dict[str, float]:
        """Naive full fine-tune mixes domain factor into semantic code (semantic drift)."""
        code = semantic_features(prog)
        for k, v in CompositionalEncoder.domain_correction(z_dom, eta).items():
            code[k] = code.get(k, 0.0) + v
        return code


def stable_hash(text: str) -> int:
    h = 2166136261
    for ch in text:
        h ^= ord(ch)
        h = (h * 16777619) & 0xFFFFFFFF
    return h


# ---------------------------------------------------------------------------
# 3. Structured domain gap + conformal transfer certificate
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class DomainParams:
    name: str
    friction: float
    latency: float
    noise: float
    gain_error: float
    payload: float

    def true_gap(self) -> float:
        # Normalized composite sim-real gap in [0, ~1.2].
        g = (0.85 * abs(self.friction - 0.70)
             + 0.90 * self.latency
             + 3.0 * self.noise
             + 1.8 * abs(self.gain_error)
             + 0.55 * self.payload)
        return max(0.0, g)


SIM_NOMINAL = DomainParams("sim_nominal", 0.70, 0.02, 0.01, 0.00, 0.0)
REAL_DOMAINS = [
    DomainParams("real_mild", 0.62, 0.15, 0.03, -0.05, 0.05),
    DomainParams("real_nominal", 0.48, 0.35, 0.06, -0.12, 0.15),
    DomainParams("real_hard", 0.40, 0.55, 0.08, -0.18, 0.22),
]


def build_conformal_residuals(seed: int = 7, n: int = 300) -> List[float]:
    """Offline paired sim-real residuals (true_gap - prior_gap_estimate)."""
    rng = random.Random(seed)
    residuals = []
    for _ in range(n):
        # prior estimator systematically optimistic (sim assumes near-nominal)
        true_g = rng.uniform(0.05, 0.85)
        prior_g = 0.20 * true_g + rng.gauss(0.0, 0.08)
        residuals.append(abs(true_g - prior_g))
    residuals.sort()
    return residuals


def conformal_quantile(residuals: List[float], alpha: float = 0.05) -> float:
    if not residuals:
        return 1.0
    idx = min(len(residuals) - 1, int(math.ceil((1 - alpha) * (len(residuals) + 1))) - 1)
    return residuals[max(0, idx)]


@dataclass
class DomainPosterior:
    prior_gap: float
    q_cal: float
    n_probes: int = 0
    obs_sum: float = 0.0

    def estimate(self) -> float:
        # Bayesian-average prior pseudo-count + observations.
        w0 = 1.0
        return (w0 * self.prior_gap + self.obs_sum) / (w0 + self.n_probes)

    def radius(self) -> float:
        # Conservative finite-sample shrinkage; 1 probe already cuts by ~1/sqrt(2).
        return self.q_cal / math.sqrt(1.0 + self.n_probes)

    def add_probe(self, y: float) -> None:
        self.n_probes += 1
        self.obs_sum += y


@dataclass
class TransferCertificate:
    allowed: bool
    margin_sim: float
    gap_upper: float
    reason: str


def sim_margin(atom: Atom, affect_boost: float = 0.0) -> float:
    """Sim safety/semantic margin for a chunk atom, stricter for fragile/affect."""
    return max(0.20, 0.70 - 0.25 * atom.difficulty - affect_boost)


def certify(atom: Atom, post: DomainPosterior, affect_boost: float = 0.0,
            lipschitz: float = 1.0) -> TransferCertificate:
    margin = sim_margin(atom, affect_boost)
    if post.n_probes == 0:
        # zero-shot: sim margin must cover the absolute gap upper bound
        upper = post.estimate() + post.radius()
    else:
        # after adaptation: residual error = conformal radius + model-mismatch
        # term growing with estimated domain distance
        upper = post.radius() + 0.10 + 0.18 * post.estimate()
    allowed = margin >= lipschitz * upper + 0.015
    if allowed:
        return TransferCertificate(True, margin, upper, "certified")
    if post.n_probes >= 5:
        return TransferCertificate(False, margin, upper, "certificate_exhausted")
    return TransferCertificate(False, margin, upper, "need_probe")


# ---------------------------------------------------------------------------
# 4. Coverage-weighted probe selection (submodular greedy)
# ---------------------------------------------------------------------------

@dataclass
class ProbeCandidate:
    name: str
    info_gain: float
    risk: float
    covers: Set[str]  # instruction-family chunk signatures it helps certify


def coverage_weighted_probe(candidates: Sequence[ProbeCandidate],
                            pending: Set[str], lam: float = 0.3) -> Optional[ProbeCandidate]:
    best, best_u = None, -1.0
    for c in candidates:
        new_cov = len(c.covers & pending)
        if new_cov == 0:
            continue
        u = c.info_gain * new_cov / (c.risk + lam)
        if u > best_u:
            best, best_u = c, u
    return best


# ---------------------------------------------------------------------------
# 5. Episode simulation: sim-to-real transfer across unseen instructions
# ---------------------------------------------------------------------------

SEEN_INSTRUCTIONS = [
    "grasp(glass,fragile)",
    "carry(tray)",
    "place(shelf)",
    "handoff(human)",
    "grasp(box,heavy)",
    "place(table,fragile)",
    "grasp(mug,hot)",
    "carry(glass,fragile)",
    "place(tray)",
    "handoff(human,fragile)",
]
UNSEEN_INSTRUCTIONS = [
    "grasp(glass,fragile) -> place(shelf,fragile)",
    "grasp(box,heavy) -> carry(box,heavy) -> place(table)",
    "grasp(mug,hot) -> carry(mug,hot) -> handoff(human,hot)",
    "grasp(glass,fragile) -> carry(glass,fragile) -> place(table,fragile)",
    "grasp(bottle,wet) -> place(tray,wet)",
    "grasp(box,heavy) -> handoff(human,heavy)",
    "carry(glass,fragile) -> place(shelf,fragile) -> handoff(human)",
    "grasp(mug,hot) -> place(tray,hot)",
]


@dataclass
class MethodConfig:
    name: str
    encoder: str            # "compositional" | "flat"
    conservative: float     # additional sim safety conservatism
    adapt_domain: bool      # update domain gap estimate with probes
    adapt_semantic: bool    # full fine-tune (causes semantic drift)
    use_certificate: bool
    use_probes: bool
    max_probes: int = 5
    probe_budget: int = 3


def evaluate_method(cfg: MethodConfig,
                    train: Sequence[ChunkProgram],
                    tests: Sequence[ChunkProgram],
                    domain: DomainParams,
                    q_cal: float,
                    seed: int = 0) -> Dict[str, float]:
    rng = random.Random(1000 + seed)
    gamma = domain.true_gap()
    total_chunks = 0
    successes = 0
    unsafe_attempts = 0
    probes = 0
    fallbacks = 0
    cert_rejects = 0
    drift_vals: List[float] = []
    pending = {f"{a.kind}:{c}" for p in tests for a in p.atoms for c in a.constraints}

    if cfg.encoder == "compositional":
        comp = CompositionalEncoder().fit(train)
    else:
        comp = None
        flat = FlatHashEncoder().fit(train)

    post = DomainPosterior(prior_gap=0.25, q_cal=q_cal)
    if cfg.adapt_domain and not cfg.use_certificate:
        # baseline adaptation uses one real calibration probe per domain
        post.add_probe(max(0.0, min(2.0, gamma + rng.gauss(0.0, 0.07))))
        probes += 1

    for prog in tests:
        if cfg.encoder == "compositional":
            sem_sim = comp.nearest_similarity(prog)
            # domain-only updates do not move semantic code; full finetune does
            if cfg.adapt_semantic:
                before = comp.encode(prog)
                after = CompositionalEncoder.finetune_all_drift(prog, min(1.0, gamma))
                drift = 1.0 - cosine(before, after)
                drift_vals.append(drift)
                sem_sim = max(0.0, sem_sim - 1.5 * drift)
        else:
            sem_sim = flat.nearest_similarity(prog)
            drift_vals.append(0.0)

        semantic_affordance = 0.52 + 0.48 * sem_sim  # separate from domain factor

        for atom in prog.atoms:
            total_chunks += 1
            margin = sim_margin(atom)
            residual_gap = gamma
            allowed_to_execute = True
            fallback = False

            if cfg.use_certificate:
                done = False
                while not done:
                    cert = certify(atom, post)
                    if cert.allowed:
                        done = True
                        allowed_to_execute = True
                        break
                    cert_rejects += 1
                    if (cfg.use_probes and post.n_probes < cfg.max_probes
                            and probes < cfg.probe_budget * len(tests)):
                        # probe measures true gap with noise; risk-aware probe cost
                        y = max(0.0, min(2.0, gamma + rng.gauss(0.0, 0.07)))
                        post.add_probe(y)
                        probes += 1
                        pending.discard(f"{atom.kind}:{atom.constraints[0] if atom.constraints else ''}")
                    else:
                        done = True
                        allowed_to_execute = False
                        fallback = True

            if not allowed_to_execute:
                # safe fallback: slow compliant mode / ask human; no unsafe attempt
                fallbacks += 1
                if rng.random() < 0.96:  # fallback still has residual execution risk
                    successes += 1
                continue

            if cfg.adapt_domain:
                residual_gap = abs(gamma - post.estimate())
            residual_gap = max(0.0, residual_gap - cfg.conservative)

            # semantic binding correctness: compositional parser binds slots;
            # flat/hash encoder suffers slot misbinding on unseen recombinations.
            if cfg.encoder == "compositional":
                binding_ok = True
            else:
                binding_ok = rng.random() < (0.62 if len(prog.atoms) > 1 else 0.90)

            need_sem = atom.difficulty + 0.08
            enough_sem = binding_ok and semantic_affordance >= need_sem
            enough_safety = margin >= residual_gap

            if not enough_safety and not cfg.use_certificate:
                unsafe_attempts += 1
            if enough_sem and enough_safety:
                successes += 1
            else:
                # failed execution is visible; no silent success
                pass

    return {
        "success_rate": successes / max(1, total_chunks),
        "probes_per_instruction": probes / max(1, len(tests)),
        "fallback_rate": fallbacks / max(1, total_chunks),
        "unsafe_attempt_rate": unsafe_attempts / max(1, total_chunks),
        "cert_reject_rate": cert_rejects / max(1, total_chunks),
        "semantic_drift": sum(drift_vals) / max(1, len(drift_vals)),
    }


def run_benchmark() -> Dict[str, Dict[str, float]]:
    train = [parse_instruction(s) for s in SEEN_INSTRUCTIONS]
    test = [parse_instruction(s) for s in UNSEEN_INSTRUCTIONS]
    assert all(train) and all(test)
    q_cal = conformal_quantile(build_conformal_residuals(), alpha=0.05)

    configs = [
        MethodConfig("B1_sim_zero_shot", "compositional", 0.0,
                     adapt_domain=False, adapt_semantic=False,
                     use_certificate=False, use_probes=False),
        MethodConfig("B2_domain_rand", "compositional", 0.55,
                     adapt_domain=False, adapt_semantic=False,
                     use_certificate=False, use_probes=False),
        MethodConfig("B3_prior_acms_hash", "flat", 0.0,
                     adapt_domain=False, adapt_semantic=False,
                     use_certificate=False, use_probes=False),
        MethodConfig("B4_finetune_all", "compositional", 0.0,
                     adapt_domain=True, adapt_semantic=True,
                     use_certificate=False, use_probes=False),
        MethodConfig("B5_FACET_T", "compositional", 0.0,
                     adapt_domain=True, adapt_semantic=False,
                     use_certificate=True, use_probes=True),
    ]

    results: Dict[str, Dict[str, float]] = {}
    for cfg in configs:
        agg = {k: 0.0 for k in ("success_rate", "probes_per_instruction",
                                "fallback_rate", "unsafe_attempt_rate",
                                "cert_reject_rate", "semantic_drift")}
        seeds = range(5)
        for d_i, dom in enumerate(REAL_DOMAINS):
            for s in seeds:
                r = evaluate_method(cfg, train, test, dom, q_cal, seed=100 * d_i + s)
                for k in agg:
                    agg[k] += r[k]
        for k in agg:
            agg[k] /= len(REAL_DOMAINS) * len(seeds)
        results[cfg.name] = {k: round(v, 3) for k, v in agg.items()}
    return results


def demo_certificate_and_probe() -> None:
    print("=" * 72)
    print("[1] 组合式解析：未见组合指令 = 已见原子块的新拼接")
    seen = [parse_instruction(s) for s in SEEN_INSTRUCTIONS]
    comp = CompositionalEncoder().fit(seen)
    flat = FlatHashEncoder().fit(seen)
    for s in ["grasp(glass,fragile)", UNSEEN_INSTRUCTIONS[0], UNSEEN_INSTRUCTIONS[3]]:
        p = parse_instruction(s)
        print(f"  instr={s}")
        print(f"    compositional_sim={comp.nearest_similarity(p):.3f} "
              f"flat_hash_sim={flat.nearest_similarity(p):.3f} "
              f"difficulty={p.difficulty():.3f}")

    print("=" * 72)
    print("[2] 共形迁移证书：探针使 gap 上界收缩，风险块保持拒绝")
    q_cal = conformal_quantile(build_conformal_residuals(), alpha=0.05)
    print(f"  q_cal(95%) = {q_cal:.3f}")
    atom_safe = Atom("carry", "tray", ())
    atom_risk = Atom("grasp", "glass", ("fragile",))
    dom = REAL_DOMAINS[0]
    post = DomainPosterior(prior_gap=0.25, q_cal=q_cal)
    rng_demo = random.Random(11)
    for n in range(4):
        c_safe = certify(atom_safe, post)
        c_risk = certify(atom_risk, post)
        print(f"  probes={n} true_gap={dom.true_gap():.3f} est={post.estimate():.3f} "
              f"U_gap={post.estimate() + post.radius():.3f} "
              f"safe_atom_allowed={c_safe.allowed} risk_atom_allowed={c_risk.allowed}")
        post.add_probe(max(0.0, min(2.0, dom.true_gap() + rng_demo.gauss(0.0, 0.07))))
    # hard domain remains un-certifiable -> safe fallback rather than blind execution
    dom_hard = REAL_DOMAINS[2]
    post_h = DomainPosterior(prior_gap=0.25, q_cal=q_cal)
    for _ in range(5):
        post_h.add_probe(max(0.0, min(2.0, dom_hard.true_gap() + rng_demo.gauss(0.0, 0.07))))
    c_hard_safe = certify(atom_safe, post_h)
    c_hard_risk = certify(atom_risk, post_h)
    print(f"  hard_domain true_gap={dom_hard.true_gap():.3f} "
          f"residual_upper={post_h.radius() + 0.10 + 0.18 * post_h.estimate():.3f} "
          f"safe_atom_allowed={c_hard_safe.allowed} "
          f"risk_atom_allowed={c_hard_risk.allowed} (risk -> fallback)")

    print("=" * 72)
    print("[3] 覆盖加权探针选择：一次域校准覆盖多类未见指令")
    candidates = [
        ProbeCandidate("max_info_grasp", 0.90, 0.35, {"grasp:fragile"}),
        ProbeCandidate("place_probe", 0.65, 0.10,
                       {"place:fragile", "place:heavy", "place:hot", "place:wet"}),
        ProbeCandidate("carry_probe", 0.55, 0.05,
                       {"carry:fragile", "carry:heavy", "carry:hot"}),
    ]
    pending = set().union(*[c.covers for c in candidates])
    chosen = coverage_weighted_probe(candidates, pending)
    print(f"  max-info-only would pick: max_info_grasp (risky, covers 1)")
    print(f"  coverage-weighted picks: {chosen.name} covers={sorted(chosen.covers)}")

    print("=" * 72)
    print("[4] 虚实 × 未见指令基准（3 个真实域 × 5 seeds，均值）")
    results = run_benchmark()
    hdr = f"{'method':<22s} {'succ':>6s} {'drift':>6s} {'unsafe':>7s} {'probe':>6s} {'fallbk':>7s} {'reject':>7s}"
    print("  " + hdr)
    for name, r in results.items():
        print(f"  {name:<22s} {r['success_rate']:>6.3f} {r['semantic_drift']:>6.3f} "
              f"{r['unsafe_attempt_rate']:>7.3f} {r['probes_per_instruction']:>6.3f} "
              f"{r['fallback_rate']:>7.3f} {r['cert_reject_rate']:>7.3f}")
    print("=" * 72)


if __name__ == "__main__":
    demo_certificate_and_probe()
