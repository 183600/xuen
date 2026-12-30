#!/usr/bin/env python3
"""DFV-DSS (Round 1): Deployable Speech-Synthesis Interaction Layer.

承接 DFV-MAS / DFV-SIM / DFV-SR，引入灵感词「应用落地」与「语音合成」：
1. UtteranceContract     : 文本语义、韵律意图、安全等级与截止期的语音契约
2. SynthProfile          : 流式 TTS 分块/前瞻长度与首包延迟-自然度-算力前沿
3. HybridTTSRouter       : 缓存安全短语库 + 风险自适应流式 TTS + 降级回退
4. RoundTripVerifier     : ASR 文本回传 + 韵律校验 + 误报/漏报模型
5. deploy_evaluate       : 闭环代理评测（延迟/自然度/语义韵律违例/任务理解）
6. sequential_certify    : 有限样本部署门禁（Clopper-Pearson / SPRT 顺序检验）
7. canary_simulation     : 金丝雀发布坏模型检出与回滚
8. drift_adaptation      : 词条/口音漂移、适配器更新与回退重认证

运行:
  cd /home/runner/work/xuen/xuen/workspace
  PYTHONPATH=.pylibs python3 deployable_speech_synthesis_dfv_r1.py
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Tuple
import numpy as np

SEED = 20261230
TIERS = ("low", "medium", "high")
TIER_PROB = np.array([0.40, 0.35, 0.25])
TIER_DEADLINE_MS = {"low": 260.0, "medium": 150.0, "high": 90.0}
CACHE_HIT = {"low": 0.10, "medium": 0.35, "high": 0.80}
VERIFY_MS = 14.0
FALLBACK_MS = 16.0
FALLBACK_SAFE = 0.985
CHAR_MS_SPEECH = 185.0


@dataclass(frozen=True)
class UtteranceContract:
    tier: str
    length: int
    duration_ms: float
    cache_hit: bool


@dataclass(frozen=True)
class SynthProfile:
    name: str
    base_ms: float
    chunk: int
    lookahead: int
    per_chunk_ms: float
    lookahead_ms: float
    per_char_ms: float
    base_q: float
    chunk_gain: float
    look_gain: float
    cache: bool = False

    def predicted_first_ms(self) -> float:
        if self.cache:
            return self.base_ms
        return (self.base_ms + self.chunk * self.per_chunk_ms
                + self.lookahead * self.lookahead_ms)

    def naturalness(self) -> float:
        if self.cache:
            return self.base_q
        q = (self.base_q + self.chunk_gain * math.log2(self.chunk)
             + self.look_gain * self.lookahead)
        return float(min(q, 0.94))


PROFILES: Dict[str, SynthProfile] = {
    "cache": SynthProfile("cache", 9.0, 0, 0, 0.0, 0.0, 0.0, 0.905, 0.0, 0.0, cache=True),
    "tiny": SynthProfile("tiny", 16.0, 4, 0, 5.0, 8.0, 5.5, 0.72, 0.010, 0.0),
    "stream_s": SynthProfile("stream_s", 28.0, 4, 1, 5.0, 8.0, 9.0, 0.78, 0.012, 0.010),
    "stream_m": SynthProfile("stream_m", 30.0, 8, 2, 5.0, 8.0, 12.0, 0.80, 0.012, 0.010),
    "stream_l": SynthProfile("stream_l", 34.0, 16, 4, 5.0, 8.0, 15.0, 0.81, 0.012, 0.010),
    "stream_xl": SynthProfile("stream_xl", 38.0, 24, 6, 5.0, 8.0, 17.0, 0.81, 0.012, 0.010),
}
NEURAL_ORDER = ("tiny", "stream_s", "stream_m", "stream_l", "stream_xl")


def sample_contracts(n: int, seed: int) -> List[UtteranceContract]:
    rng = np.random.default_rng(seed)
    out: List[UtteranceContract] = []
    for _ in range(n):
        tier = TIERS[int(rng.choice(len(TIERS), p=TIER_PROB))]
        length = int(np.clip(round(rng.lognormal(math.log(18.0), 0.50)), 6, 90))
        cache_hit = bool(rng.random() < CACHE_HIT[tier])
        out.append(UtteranceContract(tier, length, CHAR_MS_SPEECH * length, cache_hit))
    return out


def choose_profile(contract: UtteranceContract, policy: str,
                   use_cache: bool, verify: bool) -> str:
    if use_cache and contract.cache_hit:
        return "cache"
    if policy == "fixed_mid":
        return "stream_m"
    if policy == "fixed_small":
        return "stream_s"
    if policy == "adaptive":
        deadline = TIER_DEADLINE_MS[contract.tier]
        margin = VERIFY_MS if verify else 0.0
        feasible = [
            name for name in NEURAL_ORDER
            if PROFILES[name].predicted_first_ms() + margin <= deadline
        ]
        if not feasible:
            return "tiny"
        return max(feasible, key=lambda n: PROFILES[n].naturalness())
    raise ValueError(policy)


def _sample_error(tier: str, is_cache: bool, rng: np.random.Generator) -> Tuple[bool, bool]:
    """Returns (text_error, prosody_error)."""
    if is_cache:
        e = rng.random() < 0.004
        return bool(e and rng.random() < 0.6), bool(e and rng.random() >= 0.6)
    if tier == "high":
        p_text, p_pros = 0.045, 0.080
    elif tier == "medium":
        p_text, p_pros = 0.030, 0.050
    else:
        p_text, p_pros = 0.020, 0.040
    return bool(rng.random() < p_text), bool(rng.random() < p_pros)


def _verifier_decide(text_err: bool, pros_err: bool, enabled: bool,
                     rng: np.random.Generator) -> bool:
    """Return True if verifier rejects the candidate output."""
    if not enabled:
        return False
    detected = ((text_err and rng.random() < 0.94)
                or (pros_err and rng.random() < 0.90))
    if detected:
        return True
    return bool(rng.random() < 0.025)


def _run_utterance(contract: UtteranceContract, policy: str, use_cache: bool,
                   verify: bool, fallback: bool, rng: np.random.Generator) -> dict:
    profile_name = choose_profile(contract, policy, use_cache, verify)
    prof = PROFILES[profile_name]
    is_cache = prof.cache
    jitter = float(rng.lognormal(mean=0.0, sigma=0.11))
    first_ms = prof.predicted_first_ms() * jitter
    compute_ms = (5.0 if is_cache else
                  prof.base_ms + prof.per_char_ms * contract.length)
    compute_ms *= jitter
    rtf = compute_ms / contract.duration_ms

    text_err, pros_err = _sample_error(contract.tier, is_cache, rng)
    rejected = False
    fallback_used = False
    serving_ms = first_ms
    if not is_cache and verify:
        serving_ms += VERIFY_MS * jitter
        rejected = _verifier_decide(text_err, pros_err, True, rng)
    if rejected and fallback:
        fallback_used = True
        serving_ms = max(first_ms, prof.predicted_first_ms()) + FALLBACK_MS
        # fallback is a pre-verified safe template / non-speech cue
        if rng.random() < FALLBACK_SAFE:
            text_err, pros_err = False, False
        served_q = 0.80
    elif rejected and not fallback:
        # rejected audio is dropped; count as failed comprehension and no audio
        serving_ms += FALLBACK_MS
        served_q = 0.0
    else:
        served_q = prof.naturalness()

    deadline = TIER_DEADLINE_MS[contract.tier]
    timeout = serving_ms > deadline
    error_served = bool(text_err or pros_err) and not rejected
    if rejected and not fallback:
        error_served = False
    safety_violation = bool(error_served and contract.tier == "high")
    comprehension = bool((not error_served) and (not timeout)
                         and not (rejected and not fallback))
    return dict(
        profile=profile_name,
        first_ms=float(first_ms),
        serving_ms=float(serving_ms),
        rtf=float(rtf),
        quality=float(served_q if not timeout else 0.0),
        deadline=deadline,
        timeout=bool(timeout),
        rejected=bool(rejected),
        fallback=bool(fallback_used),
        error_served=bool(error_served),
        safety_violation=bool(safety_violation),
        comprehension=bool(comprehension),
    )


CONFIGS = {
    "raw_fixed_m": dict(policy="fixed_mid", use_cache=False, verify=False, fallback=False),
    "fixed_mid+verify": dict(policy="fixed_mid", use_cache=False, verify=True, fallback=True),
    "adaptive_no_cache": dict(policy="adaptive", use_cache=False, verify=True, fallback=True),
    "adaptive_no_verify": dict(policy="adaptive", use_cache=True, verify=False, fallback=False),
    "full": dict(policy="adaptive", use_cache=True, verify=True, fallback=True),
}


def deploy_evaluate(n: int = 8000, seeds: Tuple[int, ...] = (SEED,),
                    configs: Dict[str, dict] | None = None) -> Dict[str, dict]:
    configs = configs or CONFIGS
    results = {}
    for name, cfg in configs.items():
        rows = []
        for s in seeds:
            rng = np.random.default_rng(s)
            contracts = sample_contracts(n, s)
            rows.extend(_run_utterance(c, rng=rng, **cfg) for c in contracts)
        first = np.array([r["first_ms"] for r in rows])
        serving = np.array([r["serving_ms"] for r in rows])
        rtf = np.array([r["rtf"] for r in rows])
        quality = np.array([r["quality"] for r in rows])
        results[name] = dict(
            n=len(rows),
            first_p50=float(np.percentile(first, 50)),
            first_p95=float(np.percentile(first, 95)),
            serving_p95=float(np.percentile(serving, 95)),
            rtf_p95=float(np.percentile(rtf, 95)),
            deadline_miss=float(np.mean([r["timeout"] for r in rows])),
            reject_rate=float(np.mean([r["rejected"] for r in rows])),
            fallback_rate=float(np.mean([r["fallback"] for r in rows])),
            error_served=float(np.mean([r["error_served"] for r in rows])),
            safety_violation=float(np.mean([r["safety_violation"] for r in rows])),
            comprehension=float(np.mean([r["comprehension"] for r in rows])),
            mean_quality=float(np.mean([r["quality"] for r in rows if r["quality"] > 0])) if any(r["quality"] > 0 for r in rows) else 0.0,
            success_quality=float(np.mean(quality)),
        )
    return results


def binom_cdf(k: int, n: int, p: float) -> float:
    if p <= 0.0:
        return 1.0
    if p >= 1.0:
        return 1.0 if k >= n else 0.0
    logs = []
    for i in range(k + 1):
        logs.append(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
                    + i * math.log(p) + (n - i) * math.log1p(-p))
    m = max(logs)
    return float(math.exp(m) * sum(math.exp(v - m) for v in logs))


def cp_upper(k: int, n: int, delta: float = 0.05) -> float:
    """One-sided Clopper-Pearson upper bound on Bernoulli p."""
    if k >= n:
        return 1.0
    lo, hi = k / n, 1.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if binom_cdf(k, n, mid) > delta:
            lo = mid
        else:
            hi = mid
    return float(0.5 * (lo + hi))


def zero_failure_n(eps: float, delta: float) -> int:
    return int(math.ceil(math.log(delta) / math.log1p(-eps)))


def sprt_trial(p_true: float, p_ok: float = 0.01, p_bad: float = 0.04,
               alpha: float = 0.05, beta: float = 0.05,
               max_n: int = 4000, seed: int = 0) -> Tuple[str, int]:
    """Sequential probability ratio test on Bernoulli safety violations."""
    rng = np.random.default_rng(seed)
    log_a = math.log((1.0 - beta) / alpha)
    log_b = math.log(beta / (1.0 - alpha))
    llr = 0.0
    for t in range(1, max_n + 1):
        x = rng.random() < p_true
        if x:
            llr += math.log(p_bad / p_ok)
        else:
            llr += math.log((1.0 - p_bad) / (1.0 - p_ok))
        if llr >= log_a:
            return "reject_safe", t
        if llr <= log_b:
            return "certify_safe", t
    return "inconclusive", max_n


def sequential_certify(p_true: float, reps: int = 600, seed: int = SEED,
                       p_ok: float = 0.01, p_bad: float = 0.04) -> dict:
    rng = np.random.default_rng(seed)
    steps = []
    outcomes = {"certify_safe": 0, "reject_safe": 0, "inconclusive": 0}
    for r in range(reps):
        outcome, t = sprt_trial(p_true, p_ok=p_ok, p_bad=p_bad, seed=int(rng.integers(1 << 30)))
        outcomes[outcome] += 1
        steps.append(t)
    return dict(p_true=p_true, reps=reps,
                mean_steps=float(np.mean(steps)),
                p95_steps=float(np.percentile(steps, 95)),
                outcomes={k: v / reps for k, v in outcomes.items()})


def canary_simulation(reps: int = 300, seed: int = SEED) -> dict:
    """Simulate rolling canary: good p=0.004 vs regressed p=0.045."""
    rng = np.random.default_rng(seed)
    res = {}
    for label, p in (("good", 0.004), ("regressed", 0.045)):
        steps, wrong_cert, caught = [], 0, 0
        for r in range(reps):
            outcome, t = sprt_trial(p, p_ok=0.01, p_bad=0.04,
                                    seed=int(rng.integers(1 << 30)))
            steps.append(t)
            if outcome == "certify_safe":
                wrong_cert += 1
            if outcome == "reject_safe":
                caught += 1
        res[label] = dict(mean_steps=float(np.mean(steps)),
                          p95_steps=float(np.percentile(steps, 95)),
                          certify_rate=wrong_cert / reps,
                          reject_rate=caught / reps)
    return res


def drift_adaptation(seed: int = SEED) -> Dict[str, float]:
    """Proxy: accent drift reduces intelligibility; lexicon/voice adapter update
    must pass the same certificate before promotion."""
    rng = np.random.default_rng(seed)
    n = 2500
    base_err = rng.random(n) < 0.005
    drift_err = rng.random(n) < 0.035
    adapted_err = rng.random(n) < 0.006
    base_k, drift_k, adapt_k = int(base_err.sum()), int(drift_err.sum()), int(adapted_err.sum())
    return dict(
        n=n,
        base_k=base_k, base_upper=cp_upper(base_k, n),
        drift_k=drift_k, drift_upper=cp_upper(drift_k, n),
        adapt_k=adapt_k, adapt_upper=cp_upper(adapt_k, n),
        drift_detected=bool(cp_upper(drift_k, n) > 0.01),
        adapter_promoted=bool(cp_upper(adapt_k, n) <= 0.01),
    )


def fmt_table(res: Dict[str, dict]) -> str:
    header = ("config", "p50ms", "p95ms", "miss%", "qual", "err%", "viol%", "comp%", "fb%")
    lines = ["| " + " | ".join(header) + " |",
             "|" + "|".join(["---"] * len(header)) + "|"]
    for name, r in res.items():
        lines.append("| {} | {:.1f} | {:.1f} | {:.2f} | {:.3f} | {:.2f} | {:.2f} | {:.2f} | {:.1f} |".format(
            name, r["first_p50"], r["first_p95"], 100 * r["deadline_miss"],
            r["mean_quality"], 100 * r["error_served"],
            100 * r["safety_violation"], 100 * r["comprehension"],
            100 * r["fallback_rate"]))
    return "\n".join(lines)


def main() -> None:
    print("== 1. Streaming synthesis latency-quality deployment proxy ==")
    res = deploy_evaluate()
    print(fmt_table(res))
    print("\n== 2. Finite-sample deployment certificate ==")
    for eps in (0.01, 0.005):
        print(f"zero-failure n for eps={eps:.3f}, delta=0.05: {zero_failure_n(eps, 0.05)}")
    for k, n in ((0, 299), (3, 500), (8, 500)):
        print(f"observations k={k}, n={n}: CP95 upper = {cp_upper(k, n):.4f}")
    print("\n== 3. Sequential canary certification ==")
    for p in (0.004, 0.01, 0.04):
        r = sequential_certify(p)
        print("p_true={:.3f}: mean_steps={:.1f}, p95={:.1f}, outcomes={}".format(
            p, r["mean_steps"], r["p95_steps"],
            {k: round(v, 3) for k, v in r["outcomes"].items()}))
    print("\n== 4. Canary good vs regressed model ==")
    can = canary_simulation()
    for label, r in can.items():
        print("{}: mean_steps={:.1f}, p95={:.1f}, certify={:.3f}, reject={:.3f}".format(
            label, r["mean_steps"], r["p95_steps"], r["certify_rate"], r["reject_rate"]))
    print("\n== 5. Drift detection and adapter re-certification ==")
    print(drift_adaptation())
    print("\n== 6. Tail compute/RTF ==")
    for name, r in res.items():
        print("{}: serving_p95={:.1f}ms, rtf_p95={:.3f}".format(
            name, r["serving_p95"], r["rtf_p95"]))


if __name__ == "__main__":
    main()
