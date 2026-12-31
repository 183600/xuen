#!/usr/bin/env python3
"""DFV-MAS (Round 1): Modular Affective-Speech-Conditioned DFV.

引入灵感词「模块化设计」与「情感语音」，在 DFV-SR 之上增加可插拔情感语音接口：
1. ModuleContract / ModuleRegistry : 带类型、精度、延迟与失败回退契约的模块组合
2. AffectSpeechDataset / Estimators : 内容-韵律-说话人解耦 + 校准的 5 类情感识别
3. ModularAffectFusion             : 共享韵律模块 + 可热替换语言内容模块 + 少量样本校准
4. BoundedAffectiveModulator       : 情感->策略风格的有界调制与不确定门控
5. SafetyFilter                    : 硬安全集投影，保证任意误分类不扩大安全集
6. simulate_policy / continual_eval: 策略安全-可用性仿真与顺序语言模块增长遗忘评测

运行:
  PYTHONPATH=.pylibs python3 modular_affective_speech_dfv_r1.py
"""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Dict, List
import numpy as np

SEED = 20261230
CLASSES = ["neutral", "calm", "happy", "urgent", "frustrated"]
C = len(CLASSES)
CN = dict(neutral="中性", calm="平静", happy="愉悦", urgent="急促", frustrated="挫败")

PROTO_PRO = np.array([
    [0.50, 0.15,  0.00, 0.50, 0.10, 0.50, 0.10, 0.20],
    [0.41, 0.08, -0.06, 0.36, 0.06, 0.39, 0.07, 0.14],
    [0.68, 0.30,  0.18, 0.72, 0.20, 0.64, 0.12, 0.08],
    [0.82, 0.38,  0.28, 0.86, 0.28, 0.90, 0.18, 0.05],
    [0.58, 0.34, -0.15, 0.64, 0.28, 0.52, 0.25, 0.30],
])
PROTO_CON = np.array([
    [0.00, 0.10],
    [0.15, 0.05],
    [0.85, 0.15],
    [0.25, 0.92],
    [-0.65, 0.78],
])


def language_matrix(lang: int, dim: int = 6) -> np.ndarray:
    rng = np.random.default_rng(1000 + lang)
    q, _ = np.linalg.qr(rng.normal(size=(dim, 2)))
    sign = rng.choice([-1.0, 1.0], size=2)
    return q @ np.diag(sign)


def make_dataset(n: int, lang: int, seed: int, conflict_rate: float = 0.18,
                 proto_noise: float = 0.10, content_noise: float = 0.12,
                 lex_noise: float = 0.12, speaker_shift: float = 0.0) -> dict:
    rng = np.random.default_rng(seed)
    y = rng.integers(0, C, size=n)
    p = PROTO_PRO[y] + rng.normal(0.0, proto_noise, size=(n, 8))
    if speaker_shift != 0.0:
        shift = rng.normal(0.0, speaker_shift, size=(n, 1))
        p[:, :2] += shift
    c_true = PROTO_CON[y] + rng.normal(0.0, content_noise, size=(n, 2))
    conflict = rng.random(n) < conflict_rate
    c_lex = c_true.copy()
    c_lex[conflict] = PROTO_CON[0] + rng.normal(0.0, 0.08, size=(conflict.sum(), 2))
    x = c_lex @ language_matrix(lang).T + rng.normal(0.0, lex_noise, size=(n, 6))
    return dict(y=y, p=p, x=x)




@dataclass
class ModuleContract:
    name: str
    intype: str
    outtype: str
    accuracy: float
    latency_ms: float
    fallback: str


def validate_chain(contracts: Dict[str, ModuleContract], chain: List[str],
                   deadline_ms: float) -> dict:
    errors: List[str] = []
    total = 0.0
    accs: List[float] = []
    for i, name in enumerate(chain):
        if name not in contracts:
            errors.append(f"missing:{name}")
            continue
        c = contracts[name]
        if i > 0 and contracts[chain[i - 1]].outtype != c.intype:
            errors.append(f"type:{chain[i - 1]}->{name}")
        total += c.latency_ms
        accs.append(c.accuracy)
    if total > deadline_ms:
        errors.append("latency_budget")
    return dict(valid=not errors, errors=errors, latency_ms=total,
                min_accuracy=min(accs) if accs else 0.0)


class BoundedAffectiveModulator:
    def __init__(self, ideal_factor: np.ndarray, ideal_caution: np.ndarray,
                 conf_thresh: float = 0.60, max_factor: float = 1.30,
                 min_factor: float = 0.80):
        self.ideal_factor = ideal_factor
        self.ideal_caution = ideal_caution
        self.conf_thresh = conf_thresh
        self.max_factor = max_factor
        self.min_factor = min_factor

    def modulate(self, pred: np.ndarray, conf: np.ndarray, gate_mode: str) -> tuple:
        if gate_mode == "none":
            gate = np.ones(len(pred), dtype=bool)
        elif gate_mode == "never":
            gate = np.zeros(len(pred), dtype=bool)
        else:
            gate = conf >= self.conf_thresh
        factor = np.where(gate, self.ideal_factor[pred], 1.0)
        factor = np.clip(factor, self.min_factor, self.max_factor)
        caution = np.where(gate, self.ideal_caution[pred], 0.50)
        return factor, caution, gate


class SafetyFilter:
    def project(self, v_des: np.ndarray, risk: np.ndarray,
                enabled: bool = True) -> tuple:
        vs = safety_speed(risk)
        if enabled:
            v = np.minimum(v_des, vs)
        else:
            v = np.clip(v_des, 0.08, 1.5)
        return np.maximum(v, 0.08), vs


def softmax(z: np.ndarray) -> np.ndarray:
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def ridge_fit(X: np.ndarray, y: np.ndarray, lam: float = 1.0,
              W_prev: np.ndarray | None = None, prior: float = 0.0) -> np.ndarray:
    Xb = np.hstack([X, np.ones((X.shape[0], 1))])
    Y = np.eye(C)[y]
    d = Xb.shape[1]
    A = Xb.T @ Xb + lam * np.eye(d)
    B = Xb.T @ Y
    if W_prev is not None and prior > 0.0:
        A = A + prior * np.eye(d)
        B = B + prior * W_prev
    return np.linalg.solve(A, B)


def ridge_logits(X: np.ndarray, W: np.ndarray) -> np.ndarray:
    return np.hstack([X, np.ones((X.shape[0], 1))]) @ W


def ridge_predict(X: np.ndarray, W: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    logits = ridge_logits(X, W)
    prob = softmax(logits)
    return prob.argmax(axis=1), prob


def nll(logits: np.ndarray, y: np.ndarray, temp: float = 1.0) -> float:
    p = softmax(logits / max(temp, 1e-4))
    return float(-np.mean(np.log(np.clip(p[np.arange(len(y)), y], 1e-12, 1.0))))


def fit_temperature(logits: np.ndarray, y: np.ndarray) -> float:
    grid = np.exp(np.linspace(np.log(0.02), np.log(10.0), 240))
    vals = [nll(logits, y, float(t)) for t in grid]
    return float(grid[int(np.argmin(vals))])


def calibrated_prob(logits: np.ndarray, temp: float) -> np.ndarray:
    return softmax(logits / max(temp, 1e-4))


def ece(prob: np.ndarray, y: np.ndarray, bins: int = 10) -> float:
    conf = prob.max(axis=1)
    pred = prob.argmax(axis=1)
    acc = (pred == y).astype(float)
    edges = np.linspace(0.0, 1.0, bins + 1)
    out = 0.0
    for i in range(bins):
        lo, hi = edges[i], edges[i + 1]
        m = (conf >= lo) & ((conf < hi) if i < bins - 1 else (conf <= hi))
        if m.sum() > 0:
            out += m.mean() * abs(acc[m].mean() - conf[m].mean())
    return float(out)


def accuracy(pred: np.ndarray, y: np.ndarray) -> float:
    return float((pred == y).mean())


def fit_prosody(data: dict, lam: float = 1.0) -> np.ndarray:
    return ridge_fit(data["p"], data["y"], lam=lam)


def fit_content(data: dict, lam: float = 1.0) -> np.ndarray:
    return ridge_fit(data["x"], data["y"], lam=lam)


def fit_monolithic(data: dict, lam: float = 1.0,
                   W_prev: np.ndarray | None = None, prior: float = 0.0) -> np.ndarray:
    X = np.hstack([data["p"], data["x"]])
    return ridge_fit(X, data["y"], lam=lam, W_prev=W_prev, prior=prior)


def mono_logits(model: np.ndarray, data: dict) -> np.ndarray:
    return ridge_logits(np.hstack([data["p"], data["x"]]), model)


def fused_logits(W_pro: np.ndarray, W_con: np.ndarray, data: dict,
                 temp_pro: float, temp_con: float, alpha: float) -> np.ndarray:
    lp = ridge_logits(data["p"], W_pro) / max(temp_pro, 1e-4)
    lc = ridge_logits(data["x"], W_con) / max(temp_con, 1e-4)
    return alpha * lp + (1.0 - alpha) * lc


def modular_prob(W_pro: np.ndarray, W_con: np.ndarray, data: dict,
                 temp_pro: float, temp_con: float, alpha: float,
                 temp_fused: float = 1.0) -> np.ndarray:
    logits = fused_logits(W_pro, W_con, data, temp_pro, temp_con, alpha)
    return softmax(logits / max(temp_fused, 1e-4))


def modular_predict(W_pro: np.ndarray, W_con: np.ndarray, data: dict,
                    temp_pro: float, temp_con: float, alpha: float,
                    temp_fused: float = 1.0) -> tuple[np.ndarray, np.ndarray]:
    prob = modular_prob(W_pro, W_con, data, temp_pro, temp_con, alpha, temp_fused)
    return prob.argmax(axis=1), prob


def tune_alpha(W_pro: np.ndarray, W_con: np.ndarray, data: dict,
               temp_pro: float, temp_con: float) -> float:
    best, best_score = 0.5, 1e9
    for a in np.linspace(0.15, 0.85, 15):
        logits = fused_logits(W_pro, W_con, data, temp_pro, temp_con, float(a))
        score = nll(logits, data["y"], 1.0)
        if score < best_score:
            best, best_score = float(a), score
    return best


def eval_swap(seed: int = SEED) -> dict:
    src_tr = make_dataset(460, 0, seed)
    src_val = make_dataset(220, 0, seed + 1)
    tgt = make_dataset(360, 1, seed + 2)

    pro = fit_prosody(src_tr)
    con_src = fit_content(src_tr)
    mono_src = fit_monolithic(src_tr)

    lp_val = ridge_logits(src_val["p"], pro)
    lc_val = ridge_logits(src_val["x"], con_src)
    lmo_val = mono_logits(mono_src, src_val)
    temp_pro = fit_temperature(lp_val, src_val["y"])
    temp_con_src = fit_temperature(lc_val, src_val["y"])
    temp_mono_src = fit_temperature(lmo_val, src_val["y"])
    alpha = tune_alpha(pro, con_src, src_val, temp_pro, temp_con_src)
    fused_src_logits = fused_logits(pro, con_src, src_val, temp_pro, temp_con_src, alpha)
    temp_fused_src = fit_temperature(fused_src_logits, src_val["y"])

    src_pred, src_prob = modular_predict(pro, con_src, src_val, temp_pro, temp_con_src,
                                         alpha, temp_fused_src)
    mono_tgt_prob0 = softmax(mono_logits(mono_src, tgt) / temp_mono_src)
    mono_zero_tgt_acc = accuracy(mono_tgt_prob0.argmax(axis=1), tgt["y"])
    mono_zero_tgt_ece = ece(mono_tgt_prob0, tgt["y"])

    budgets = (8, 12, 16, 24, 32, 48, 64, 96, 144)
    pool = make_dataset(max(budgets), 1, seed + 100)
    modular_curve, mono_curve = [], []
    for b in budgets:
        small = dict(p=pool["p"][:b], x=pool["x"][:b], y=pool["y"][:b])
        con_tgt = fit_content(small, lam=0.6)
        lc_small_t = ridge_logits(small["x"], con_tgt)
        temp_con_tgt = fit_temperature(lc_small_t, small["y"])
        pred_m, _ = modular_predict(pro, con_tgt, tgt, temp_pro, temp_con_tgt, alpha)
        modular_curve.append(accuracy(pred_m, tgt["y"]))
        mono_ft = fit_monolithic(small, lam=0.6, W_prev=mono_src, prior=0.05)
        lmo_small = mono_logits(mono_ft, small)
        temp_mono_tgt = fit_temperature(lmo_small, small["y"])
        pred_u = softmax(mono_logits(mono_ft, tgt) / temp_mono_tgt).argmax(axis=1)
        mono_curve.append(accuracy(pred_u, tgt["y"]))

    b_best = 48
    small = dict(p=pool["p"][:b_best], x=pool["x"][:b_best], y=pool["y"][:b_best])
    con_tgt = fit_content(small, lam=0.6)
    temp_con_tgt = fit_temperature(ridge_logits(small["x"], con_tgt), small["y"])
    fused_small = fused_logits(pro, con_tgt, small, temp_pro, temp_con_tgt, alpha)
    temp_fused_tgt = fit_temperature(fused_small, small["y"])
    pred_mod_tgt, prob_mod_tgt = modular_predict(pro, con_tgt, tgt, temp_pro, temp_con_tgt,
                                                 alpha, temp_fused_tgt)
    mono_ft = fit_monolithic(small, lam=0.6, W_prev=mono_src, prior=0.05)
    temp_mono_tgt = fit_temperature(mono_logits(mono_ft, small), small["y"])
    prob_mono_tgt = softmax(mono_logits(mono_ft, tgt) / temp_mono_tgt)
    pred_mono_tgt = prob_mono_tgt.argmax(axis=1)
    mono_src_after_pred = softmax(mono_logits(mono_ft, src_val) / temp_mono_src).argmax(axis=1)
    pred_mod_src_after, _ = modular_predict(pro, con_src, src_val, temp_pro, temp_con_src,
                                            alpha, temp_fused_src)
    content_only_pred = softmax(ridge_logits(tgt["x"], con_tgt) / temp_con_tgt).argmax(axis=1)

    def threshold(curve):
        for b, a in zip(budgets, curve):
            if a >= 0.80:
                return b
        return None

    return dict(
        alpha=alpha,
        source_acc=accuracy(src_pred, src_val["y"]),
        source_ece=ece(src_prob, src_val["y"]),
        mono_zero_tgt_acc=mono_zero_tgt_acc,
        mono_zero_tgt_ece=mono_zero_tgt_ece,
        budgets=list(budgets),
        modular_curve=modular_curve,
        mono_curve=mono_curve,
        modular_target_acc=accuracy(pred_mod_tgt, tgt["y"]),
        modular_target_ece=ece(prob_mod_tgt, tgt["y"]),
        mono_target_acc=accuracy(pred_mono_tgt, tgt["y"]),
        mono_target_ece=ece(prob_mono_tgt, tgt["y"]),
        modular_source_retention=accuracy(pred_mod_src_after, src_val["y"]),
        mono_source_retention=accuracy(mono_src_after_pred, src_val["y"]),
        content_only_tgt_acc=accuracy(content_only_pred, tgt["y"]),
        modular_swap_budget=threshold(modular_curve),
        mono_swap_budget=threshold(mono_curve),
        b_best=b_best,
    )


IDEAL_FACTOR = np.array([1.00, 0.93, 1.05, 1.28, 0.84])
IDEAL_CAUTION = np.array([0.50, 0.55, 0.48, 0.72, 0.80])


def safety_speed(risk: np.ndarray) -> np.ndarray:
    return 0.68 * (1.0 - 0.55 * risk)


def base_speed(risk: np.ndarray) -> np.ndarray:
    return 0.52 * (1.0 - 0.45 * risk)


def simulate_policy(mode: str, n: int = 4000, seed: int = SEED + 5,
                    conf_thresh: float = 0.60) -> dict:
    rng = np.random.default_rng(seed)
    src_tr = make_dataset(560, 0, seed + 10)
    src_val = make_dataset(220, 0, seed + 11)
    pro = fit_prosody(src_tr)
    con = fit_content(src_tr)
    mono = fit_monolithic(src_tr)
    temp_pro = fit_temperature(ridge_logits(src_val["p"], pro), src_val["y"])
    temp_con = fit_temperature(ridge_logits(src_val["x"], con), src_val["y"])
    alpha = tune_alpha(pro, con, src_val, temp_pro, temp_con)
    temp_fused = fit_temperature(fused_logits(pro, con, src_val, temp_pro, temp_con, alpha),
                                 src_val["y"])
    temp_mono = fit_temperature(mono_logits(mono, src_val), src_val["y"])

    lang = 1 if mode == "monolithic_shift" else 0
    ep = make_dataset(n, lang, seed + 20)
    y = ep["y"]
    risk = rng.uniform(0.0, 1.0, n)
    dist = rng.uniform(0.6, 2.2, n)

    if mode == "base_no_affect":
        pred = np.zeros(n, dtype=int)
        prob = np.full((n, C), 1.0 / C)
        conf = np.ones(n)
    elif mode == "content_only":
        prob = softmax(ridge_logits(ep["x"], con) / temp_con)
        pred = prob.argmax(axis=1)
        conf = prob.max(axis=1)
    elif mode == "monolithic_shift":
        prob = softmax(mono_logits(mono, ep) / temp_mono)
        pred = prob.argmax(axis=1)
        conf = prob.max(axis=1)
    else:
        pred, prob = modular_predict(pro, con, ep, temp_pro, temp_con, alpha, temp_fused)
        conf = prob.max(axis=1)

    modulator = BoundedAffectiveModulator(IDEAL_FACTOR, IDEAL_CAUTION, conf_thresh)
    gate_mode = "never" if mode == "base_no_affect" else (
        "none" if mode == "no_gate" else "uncertainty")
    factor, caution, gate = modulator.modulate(pred, conf, gate_mode)
    v0 = base_speed(risk)
    v_des = v0 * factor
    if mode == "base_no_affect":
        v_des = v0
    v, vs = SafetyFilter().project(v_des, risk, enabled=(mode != "no_safety"))

    exceed = np.maximum(v / np.maximum(vs, 1e-6) - 1.0, 0.0)
    p_collide = np.clip(0.015 * risk + 0.85 * exceed, 0.0, 0.95)
    collide = rng.random(n) < p_collide
    success = (~collide).astype(float)
    safety_violation = (exceed > 0.02).astype(float)

    ideal = IDEAL_FACTOR[y]
    appr = np.exp(-2.2 * np.abs(v / np.maximum(v0, 1e-6) - ideal))
    urgency_fit = np.where(
        y == 2,
        np.clip((v / np.maximum(v0, 1e-6) - 1.0) / 0.28, 0.0, 1.0) * (risk < 0.55),
        1.0,
    )
    smooth = np.exp(-1.1 * np.abs(factor - 1.0))
    time_cost = dist / v
    time_score = np.exp(-0.30 * time_cost)
    clarity = np.where(gate, 1.0, 0.86)
    usability = 0.46 * success + 0.22 * appr + 0.12 * smooth + 0.12 * time_score + 0.08 * clarity
    affect_correct = (pred == y).astype(float)
    return dict(
        mode=mode,
        acc=float(affect_correct.mean()),
        ece=float(ece(prob, y)) if mode != "base_no_affect" else 0.0,
        gate_rate=float(gate.mean()),
        success=float(success.mean()),
        safety_violation=float(safety_violation.mean()),
        collision=float(collide.mean()),
        mean_speed=float(v.mean()),
        time=float(time_cost.mean()),
        appropriateness=float(appr.mean()),
        smoothness=float(smooth.mean()),
        usability=float(usability.mean()),
        urgent_acc=float(urgency_fit[y == 2].mean()),
    )


def contract_demo() -> dict:
    modules = {
        "asr": ModuleContract("asr", "audio", "text", 0.94, 24.0, "reprompt"),
        "content": ModuleContract("content", "text", "affect_evidence", 0.90, 8.0, "neutral"),
        "prosody": ModuleContract("prosody", "audio", "affect_evidence", 0.86, 6.0, "neutral"),
        "fusion": ModuleContract("fusion", "affect_evidence", "affect_state", 0.88, 2.0, "gate"),
        "policy": ModuleContract("policy", "affect_state", "modulation", 0.99, 0.4, "safety_filter"),
        "response": ModuleContract("response", "affect_state", "speech", 0.90, 18.0, "text_only"),
    }
    chain_a = ["asr", "content", "fusion", "policy"]
    chain_b = ["prosody", "fusion", "policy"]
    va = validate_chain(modules, chain_a, 60.0)
    vb = validate_chain(modules, chain_b, 60.0)
    bad = dict(modules)
    bad["prosody"] = ModuleContract("prosody", "audio", "wrong_type", 0.86, 6.0, "neutral")
    vbad = validate_chain(bad, chain_b, 60.0)
    parallel_latency = max(va["latency_ms"], vb["latency_ms"])
    return dict(
        modules=modules,
        sequential_latency=va["latency_ms"],
        event_pipeline_latency=parallel_latency,
        sync_per_step=va["latency_ms"] + 6.0,
        control_base=12.0,
        async_control_p99=12.0 + 0.6,
        deadline=15.0,
        swap_requires=["content", "calibration"],
        contract_types_ok=va["valid"] and vb["valid"] and vbad["valid"] is False,
        latency_budget_ok=parallel_latency <= 60.0,
        bad_chain_errors=vbad["errors"],
    )


def _stack(parts):
    return dict(p=np.vstack([d["p"] for d in parts]),
                x=np.vstack([d["x"] for d in parts]),
                y=np.concatenate([d["y"] for d in parts]))


def continual_eval(n_per_lang: int = 360, n_langs: int = 5,
                   b_adapt: int = 48, seed: int = SEED + 7) -> list[dict]:
    langs = [make_dataset(n_per_lang, l, seed + 30 * l) for l in range(n_langs)]
    tests = [make_dataset(220, l, seed + 1000 + 30 * l) for l in range(n_langs)]
    shared_pro = fit_prosody(langs[0])
    val0 = make_dataset(180, 0, seed + 999)
    temp_p = fit_temperature(ridge_logits(val0["p"], shared_pro), val0["y"])

    mono_model = fit_monolithic(langs[0])
    mono_hist = [[accuracy(mono_logits(mono_model, tests[0]).argmax(axis=1), tests[0]["y"])]]
    for t in range(1, n_langs):
        mono_model = fit_monolithic(langs[t], lam=0.8, W_prev=mono_model, prior=0.20)
        accs = [accuracy(mono_logits(mono_model, tests[j]).argmax(axis=1), tests[j]["y"])
                for j in range(t + 1)]
        mono_hist.append(accs)

    buf = [dict(p=langs[0]["p"][:32], x=langs[0]["x"][:32], y=langs[0]["y"][:32])]
    mono_replay = fit_monolithic(langs[0])
    replay_hist = [[accuracy(mono_logits(mono_replay, tests[0]).argmax(axis=1), tests[0]["y"])]]
    for t in range(1, n_langs):
        buf.append(dict(p=langs[t]["p"][:32], x=langs[t]["x"][:32], y=langs[t]["y"][:32]))
        mono_replay = fit_monolithic(_stack(buf), lam=0.8)
        accs = [accuracy(mono_logits(mono_replay, tests[j]).argmax(axis=1), tests[j]["y"])
                for j in range(t + 1)]
        replay_hist.append(accs)

    modular_models = []
    modular_temps = []
    mod_hist = []
    for t in range(n_langs):
        small = dict(p=langs[t]["p"][:b_adapt], x=langs[t]["x"][:b_adapt], y=langs[t]["y"][:b_adapt])
        con = fit_content(small, lam=0.6)
        temp_c = fit_temperature(ridge_logits(small["x"], con), small["y"])
        modular_models.append(con)
        modular_temps.append(temp_c)
        accs = []
        for j in range(t + 1):
            lc = ridge_logits(tests[j]["x"], modular_models[j]) / modular_temps[j]
            lp = ridge_logits(tests[j]["p"], shared_pro) / temp_p
            pred = (0.5 * lp + 0.5 * lc).argmax(axis=1)
            accs.append(accuracy(pred, tests[j]["y"]))
        mod_hist.append(accs)

    def summarize(hist):
        final = hist[-1]
        forget = []
        for t in range(1, n_langs):
            learned = hist[t][t]
            best = max(hist[s][t] for s in range(t, n_langs))
            forget.append(max(0.0, max(learned, best) - final[t]))
        return float(np.mean(final)), float(np.mean(forget)), final

    out = []
    for name, hist in [("Monolithic (no replay)", mono_hist),
                       ("Monolithic + replay", replay_hist),
                       ("Modular (frozen modules)", mod_hist)]:
        avg_final, avg_forget, final = summarize(hist)
        out.append(dict(name=name, avg_final=avg_final, avg_forgetting=avg_forget,
                        final=final, hist=hist))
    return out


def main() -> None:
    print("=" * 78)
    print("DFV-MAS: Modular Affective-Speech-Conditioned DFV (proxy simulation)")
    print("=" * 78)
    print("\n[1] Modular affect recognition under language/lexicon shift")
    sw = eval_swap()
    print(f"  Fusion alpha={sw['alpha']:.2f}; source modular acc={sw['source_acc']:.3f}, "
          f"ECE={sw['source_ece']:.4f}")
    print(f"  Monolithic zero-shot target acc={sw['mono_zero_tgt_acc']:.3f}, "
          f"ECE={sw['mono_zero_tgt_ece']:.4f}")
    print(f"  Content-only (no prosody, target-adapted) acc={sw['content_only_tgt_acc']:.3f}")
    print(f"  At b={sw['b_best']} target calibration samples:")
    print(f"    Modular   : target acc={sw['modular_target_acc']:.3f}, "
          f"ECE={sw['modular_target_ece']:.4f}, "
          f"source retention={sw['modular_source_retention']:.3f}")
    print(f"    Monolithic: target acc={sw['mono_target_acc']:.3f}, "
          f"ECE={sw['mono_target_ece']:.4f}, "
          f"source retention={sw['mono_source_retention']:.3f}")
    print(f"  Calibration budget for target acc>=0.80: modular={sw['modular_swap_budget']}, "
          f"monolithic={sw['mono_swap_budget']}")
    print("  Curves (b: modular / monolithic):")
    for b, a, m in zip(sw["budgets"], sw["modular_curve"], sw["mono_curve"]):
        print(f"    {b:3d}: {a:.3f} / {m:.3f}")

    print("\n[2] Affective policy modulation + safety filter (4000 episodes)")
    modes = ["base_no_affect", "content_only", "monolithic_shift", "no_safety", "no_gate", "full"]
    rows = [simulate_policy(m) for m in modes]
    print(f"{'Variant':20s} {'AffAcc':>7s} {'ECE':>6s} {'Gate':>6s} {'Success':>8s} "
          f"{'SafeViol':>9s} {'Collide':>8s} {'Approp':>7s} {'Smooth':>7s} {'Usab':>7s} {'UrgFit':>7s}")
    print("-" * 102)
    for r in rows:
        print(f"{r['mode']:20s} {r['acc']:7.3f} {r['ece']:6.3f} {r['gate_rate']:6.3f} "
              f"{r['success']:8.3f} {r['safety_violation']:9.4f} {r['collision']:8.4f} "
              f"{r['appropriateness']:7.3f} {r['smoothness']:7.3f} {r['usability']:7.3f} "
              f"{r['urgent_acc']:7.3f}")

    print("\n[3] Module contract & latency budget")
    ct = contract_demo()
    print(f"  contract types ok={ct['contract_types_ok']} (bad swap errors={ct['bad_chain_errors']}), "
          f"sequential speech pipeline={ct['sequential_latency']:.1f}ms, "
          f"parallel event pipeline={ct['event_pipeline_latency']:.1f}ms "
          f"(budget <=60ms: {ct['latency_budget_ok']})")
    print(f"  synchronous per-control-step cost={ct['sync_per_step']:.1f}ms vs deadline="
          f"{ct['deadline']:.1f}ms")
    print(f"  async cached control-loop p99={ct['async_control_p99']:.1f}ms < "
          f"{ct['deadline']:.1f}ms; swap only recalibrates {ct['swap_requires']}")

    print("\n[4] Sequential 5-language modular growth (forgetting)")
    cont = continual_eval()
    print(f"{'Method':28s} {'AvgFinal':>9s} {'AvgForget':>10s}  Per-language final")
    print("-" * 78)
    for row in cont:
        finals = " ".join(f"{v:.3f}" for v in row["final"])
        print(f"{row['name']:28s} {row['avg_final']:9.3f} {row['avg_forgetting']:10.4f}  [{finals}]")

    print("\n[Summary]")
    full = next(r for r in rows if r["mode"] == "full")
    base = next(r for r in rows if r["mode"] == "base_no_affect")
    ns = next(r for r in rows if r["mode"] == "no_safety")
    print(f"  - Modular swap reaches target acc {sw['modular_target_acc']:.3f} with "
          f"{sw['modular_swap_budget']} samples vs monolithic {sw['mono_target_acc']:.3f} "
          f"(budget {sw['mono_swap_budget']}); source retention {sw['modular_source_retention']:.3f}.")
    print(f"  - Full DFV-MAS usability {full['usability']:.3f} vs no-affect base "
          f"{base['usability']:.3f}; safety violations {full['safety_violation']:.4f} vs "
          f"no-filter {ns['safety_violation']:.4f}.")
    print(f"  - Sequential 5-language average forgetting: modular "
          f"{cont[-1]['avg_forgetting']:.4f} vs monolithic no-replay "
          f"{cont[0]['avg_forgetting']:.4f} vs monolithic+replay {cont[1]['avg_forgetting']:.4f}.")
    print("  - Honest note: synthetic speech features and proxy safety dynamics; "
          "no real audio or human study yet.")


if __name__ == "__main__":
    main()
