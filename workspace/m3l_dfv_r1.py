#!/usr/bin/env python3
"""M3L-DFV (Round 1): 多模态大模型 + 多语言支持驱动的 Depth-Flow-Vocab 演进

灵感词：多模态大模型 / 多语言支持

承接 DFV-R（感知-流-锚定 + 产学研用），本轮做两点增量：
1. 多模态大模型 (MLLM) 慢环语义-几何规划器：从 RGB-D + 指令输出细粒度
   属性/空间指代/可操作区域，并把高层子目标注入流匹配条件；再用深度拓扑
   做几何可行性门控，抑制 MLLM 空间幻觉。
2. 多语言支持：构建语言无关的概念瓶颈 (Multilingual Concept Bottleneck,
   MCB)，将任意语言指令映射到共享概念向量 z_c，不经过机器翻译链，
   支持混合语码 (code-switch) 与低资源语言；配语言适配器 LoRA 与跨语言
   锚点扩展。

实现为可复现的合成概念接地 + 几何门控仿真（仅依赖 numpy）。
"""
from __future__ import annotations

import time
import numpy as np

SEED = 20261230
D_CONCEPT = 6  # 6 个语义轴: 物体/颜色/形状/关系/可操作/区域

LANGUAGES = ["en", "zh", "es", "fr", "de", "ar", "sw", "hi"]
# 语言资源丰度 rho_l ∈ (0,1]
RHO = {
    "en": 1.00, "zh": 0.94, "es": 0.86, "fr": 0.86,
    "de": 0.86, "ar": 0.66, "sw": 0.62, "hi": 0.68,
}
HIGH = {"en", "zh", "es", "fr", "de"}
LOW = {"ar", "sw", "hi"}

# 12 个组合任务：每轴取值 ±1（物体/颜色/形状/关系/可操作/区域）
CONCEPTS = np.array([
    [ 1,  1,  1,  1,  1,  1],
    [ 1,  1, -1,  1,  1,  1],
    [-1,  1,  1,  1,  1,  1],
    [-1, -1,  1,  1,  1,  1],
    [-1, -1, -1,  1,  1,  1],
    [ 1, -1, -1,  1,  1,  1],
    [ 1,  1,  1, -1, -1, -1],
    [-1,  1, -1, -1, -1, -1],
    [ 1, -1,  1, -1, -1, -1],
    [-1, -1,  1, -1, -1, -1],
    [ 1,  1, -1, -1,  1, -1],
    [-1, -1, -1, -1,  1, -1],
], dtype=float)
CONCEPTS /= np.linalg.norm(CONCEPTS, axis=1, keepdims=True)

# ---------- 方法配置 ----------
# sigma: 概念接地噪声（与语言资源 rho 相关）
# p_halluc: MLLM 空间幻觉概率（低资源/杂乱更高）
# gated: 是否用深度几何门控拒绝不可行幻觉
# mllm: 是否启用 MLLM 慢环（提升细粒度属性与可操作区域，但引入幻觉）
# slow_loop: 是否有 MLLM 慢环额外延迟
METHODS = {
    "DFV-R (CLIP-Mono)":      dict(kind="clip",    sigma0=0.55, sigma_en=0.22, mt=0.0,  p_halluc=0.0,  gated=False, mllm=False, lat_fast=14.5, lat_slow=0.0),
    "MT+CLIP":                dict(kind="mtclip",  sigma0=0.28, sigma_en=0.20, mt=0.55, p_halluc=0.0,  gated=False, mllm=False, lat_fast=22.0, lat_slow=0.0),
    "MLLM-Only (Slow)":       dict(kind="mllm",    sigma0=0.34, sigma_en=0.18, mt=0.0,  p_halluc=0.18, gated=False, mllm=True,  lat_fast=120.0, lat_slow=120.0),
    "DFV-R + MCB (w/o MLLM)": dict(kind="mcb",     sigma0=0.24, sigma_en=0.18, mt=0.0,  p_halluc=0.0,  gated=False, mllm=False, lat_fast=15.2, lat_slow=0.0),
    "M3L-DFV w/o MCB":        dict(kind="mllm_mt", sigma0=0.28, sigma_en=0.18, mt=0.30, p_halluc=0.16, gated=True,  mllm=True,  lat_fast=15.6, lat_slow=105.0),
    "M3L-DFV w/o Gate":       dict(kind="mllm",    sigma0=0.18, sigma_en=0.12, mt=0.0,  p_halluc=0.18, gated=False, mllm=True,  lat_fast=15.6, lat_slow=105.0),
    "M3L-DFV (Full)":         dict(kind="full",    sigma0=0.18, sigma_en=0.12, mt=0.0,  p_halluc=0.18, gated=True,  mllm=True,  lat_fast=15.6, lat_slow=105.0),
}


def grounding_noise(method_cfg: dict, lang: str, code_switch: bool) -> float:
    """返回该语言/方法下概念估计的等效噪声 sigma。"""
    rho = RHO[lang]
    kind = method_cfg["kind"]
    if kind == "clip":
        if lang == "en":
            return method_cfg["sigma_en"]
        # 单语 CLIP 文本编码器对非英语几乎无语义对齐：词汇覆盖差 -> 高噪声
        return method_cfg["sigma0"] * (1.0 + 0.6 * (1.0 - rho))
    if kind == "mtclip":
        # 机器翻译级联误差 + CLIP 噪声，低资源语言 MT 更差
        if lang == "en":
            return method_cfg["sigma_en"]
        mt_err = method_cfg["mt"] * (0.35 + 0.65 * (1.0 - rho))
        return method_cfg["sigma0"] + mt_err
    if kind == "mcb":
        # 共享概念瓶颈：仅剩语言残差，无翻译级联
        return method_cfg["sigma0"] + 0.30 * (1.0 - rho)
    if kind == "mllm":
        # MLLM 多语言对齐 + 细粒度属性
        s = method_cfg["sigma0"] + 0.20 * (1.0 - rho)
        return s * (1.35 if code_switch else 1.0)
    if kind == "mllm_mt":
        s = method_cfg["sigma0"] + 0.28 * (1.0 - rho) + method_cfg["mt"] * (1.0 - rho)
        return s * (1.35 if code_switch else 1.0)
    if kind == "full":
        s = method_cfg["sigma0"] + 0.18 * (1.0 - rho)
        return s * (1.15 if code_switch else 1.0)
    raise ValueError(kind)


def simulate_episode(method_cfg: dict, concept_idx: int, lang: str,
                     rng: np.random.Generator, clutter: float,
                     code_switch: bool = False):
    """返回 (success, grounded, hallucinated, gated_out, unsafe_attempt)。"""
    z_star = CONCEPTS[concept_idx]
    sigma = grounding_noise(method_cfg, lang, code_switch)
    z_hat = z_star + rng.normal(0.0, sigma / np.sqrt(D_CONCEPT), size=D_CONCEPT)
    z_hat /= np.linalg.norm(z_hat) + 1e-12
    cos_sim = float(z_hat @ z_star)
    grounded = cos_sim >= 0.96

    mllm = method_cfg["mllm"]
    p_halluc = method_cfg["p_halluc"] * (0.45 + 0.55 * (1.0 - RHO[lang])) * (0.7 + 0.6 * clutter)
    hallucinated = bool(mllm and rng.random() < p_halluc)
    gated_out = False
    unsafe = False
    if hallucinated:
        if method_cfg["gated"]:
            # 几何可行性门控：以 recall 捕捉空间冲突幻觉，回退到 MCB 输出
            gated_out = rng.random() < 0.88
        else:
            unsafe = True
            grounded = False  # 未被门控的幻觉直接导致错误执行

    # 流匹配策略的几何/控制成功概率：MLLM 提供可操作区域与子目标
    p_geom = 0.82 if not mllm else 0.92
    p_geom *= (1.0 - 0.10 * clutter)
    if method_cfg["gated"] and gated_out:
        p_geom = 0.80  # 回退到 MCB 条件，几何成功率回落
    geom_ok = rng.random() < p_geom
    success = bool(grounded and geom_ok)

    # 门控通过后的 MLLM 细粒度属性增益：即使概念余弦略低，也可恢复
    if (not success) and mllm and grounded is False and (not unsafe) and cos_sim >= 0.90:
        if rng.random() < 0.65:
            success = bool(geom_ok)
    return success, bool(grounded), hallucinated, gated_out, unsafe


def paired_bootstrap(a: np.ndarray, b: np.ndarray, n_boot: int = 2000,
                     seed: int = 0):
    rng = np.random.default_rng(seed)
    diff = a.astype(float) - b.astype(float)
    n = len(diff)
    idx = rng.integers(0, n, size=(n_boot, n))
    boot = diff[idx].mean(axis=1)
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return float(diff.mean()), float(lo), float(hi)


def non_square_encoder_check(rng: np.random.Generator):
    """验证 MCB 的闭式对齐：语言投影 W_l 用平行任务语料最小二乘估计，
    跨语言检索 top-1 命中率应显著高于未对齐随机投影。"""
    n = 600
    z = rng.normal(size=(n, D_CONCEPT))
    z /= np.linalg.norm(z, axis=1, keepdims=True)
    results = {}
    for lang in ["zh", "sw"]:
        # 语言特定观测 = 共享概念经语言矩阵 + 残差
        W_true = rng.normal(size=(D_CONCEPT, D_CONCEPT))
        noise = 0.25 if lang == "zh" else 0.45
        x = z @ W_true + rng.normal(0.0, noise, size=(n, D_CONCEPT))
        W_hat, *_ = np.linalg.lstsq(x[:300], z[:300], rcond=None)
        z_pred = x[300:] @ W_hat
        z_pred /= np.linalg.norm(z_pred, axis=1, keepdims=True)
        sim = z_pred @ z[300:].T
        top1 = float(np.mean(sim.argmax(axis=1) == np.arange(len(sim))))
        raw = x[300:] / np.linalg.norm(x[300:], axis=1, keepdims=True)
        sim_raw = raw @ z[300:].T
        raw_top1 = float(np.mean(sim_raw.argmax(axis=1) == np.arange(len(sim))))
        results[lang] = (raw_top1, top1)
    return results


def main():
    rng = np.random.default_rng(SEED)
    t0 = time.time()
    print("=" * 78)
    print("M3L-DFV Simulation (Round 1: Multimodal LLM x Multilingual Support)")
    print("=" * 78)
    print(f"seed={SEED}, D_concept={D_CONCEPT}, languages={LANGUAGES}")
    print("method set:", ", ".join(METHODS.keys()))

    N_PER_LANG = 300
    N_METHODS = len(METHODS)
    n_episodes = N_PER_LANG * len(LANGUAGES)

    # 主实验
    success = {m: np.zeros(n_episodes, dtype=bool) for m in METHODS}
    grounded_mat = {m: np.zeros(n_episodes, dtype=bool) for m in METHODS}
    unsafe_mat = {m: np.zeros(n_episodes, dtype=bool) for m in METHODS}
    gated_mat = {m: np.zeros(n_episodes, dtype=bool) for m in METHODS}
    etas = {m: np.zeros(n_episodes) for m in METHODS}  # 合成延迟
    lang_of = np.empty(n_episodes, dtype=object)
    is_cs = np.zeros(n_episodes, dtype=bool)

    base_lat = {}
    for mi, (m, cfg) in enumerate(METHODS.items()):
        k = 0
        for lang in LANGUAGES:
            for ep in range(N_PER_LANG):
                concept_idx = int(rng.integers(0, len(CONCEPTS)))
                clutter = float(rng.uniform(0.0, 1.0))
                cs = bool(rng.random() < 0.18)
                ok, g, h, go, un = simulate_episode(cfg, concept_idx, lang, rng, clutter, cs)
                success[m][k] = ok
                grounded_mat[m][k] = g
                unsafe_mat[m][k] = un
                gated_mat[m][k] = go
                lang_of[k] = lang
                is_cs[k] = cs
                eta = cfg["lat_fast"] + (0.12 * cfg["lat_slow"] if cfg["lat_slow"] > 0 else 0.0)
                etas[m][k] = eta + rng.normal(0.0, 0.4)
                k += 1
        base_lat[m] = (cfg["lat_fast"], cfg["lat_slow"])

    # 按语言统计 Full
    full = "M3L-DFV (Full)"
    dfv = "DFV-R (CLIP-Mono)"
    print("\n[1] 主实验：成功率 / 语义接地率 / 未门控幻觉率")
    print(f"{'method':<26}{'Succ':>8}{'95%CI':>18}{'Ground':>8}{'Unsafe':>8}{'Gated':>8}")
    print("-" * 78)
    for m in METHODS:
        s = success[m].mean()
        n = len(success[m])
        se = np.sqrt(max(s * (1 - s), 1e-12) / n)
        ci = 1.96 * se
        print(f"{m:<26}{s:>7.1%}  [{s-ci:>5.1%},{s+ci:>5.1%}]"
              f"{grounded_mat[m].mean():>8.1%}{unsafe_mat[m].mean():>8.1%}"
              f"{gated_mat[m].mean():>8.1%}")

    print("\n[2] 分语言成功率（Full vs DFV-R-CLIP vs MT+CLIP）")
    print(f"{'lang':<6}{'rho':>5}{'DFV-R':>9}{'MT+CLIP':>9}{'MCB-only':>10}{'M3L-Full':>10}{'Full-CS':>9}")
    print("-" * 60)
    per_lang_full = {}
    for lang in LANGUAGES:
        mask = (lang_of == lang) & (~is_cs)
        cs_mask = (lang_of == lang) & is_cs
        vals = []
        for m in ["DFV-R (CLIP-Mono)", "MT+CLIP", "DFV-R + MCB (w/o MLLM)", full]:
            vals.append(success[m][mask].mean() if mask.any() else 0.0)
        cs_val = success[full][cs_mask].mean() if cs_mask.any() else 0.0
        per_lang_full[lang] = vals[-1]
        print(f"{lang:<6}{RHO[lang]:>5.2f}{vals[0]:>9.1%}{vals[1]:>9.1%}{vals[2]:>10.1%}{vals[3]:>10.1%}{cs_val:>9.1%}")

    high_mask = np.array([l in HIGH for l in lang_of]) & (~is_cs)
    low_mask = np.array([l in LOW for l in lang_of]) & (~is_cs)
    print(f"High-resource avg: DFV-R={success[dfv][high_mask].mean():.1%} "
          f"M3L-Full={success[full][high_mask].mean():.1%}")
    print(f"Low-resource  avg: DFV-R={success[dfv][low_mask].mean():.1%} "
          f"M3L-Full={success[full][low_mask].mean():.1%}")
    gap_dfv = success[dfv][high_mask].mean() - success[dfv][low_mask].mean()
    gap_full = success[full][high_mask].mean() - success[full][low_mask].mean()
    print(f"Cross-lingual gap (High-Low): DFV-R={gap_dfv:.1%}  M3L-Full={gap_full:.1%}")

    print("\n[3] 配对 bootstrap 差值 (5000 次)")
    for b in ["MT+CLIP", "DFV-R + MCB (w/o MLLM)", "M3L-DFV w/o Gate", "M3L-DFV w/o MCB"]:
        d, lo, hi = paired_bootstrap(success[full], success[b], 5000, SEED)
        print(f"  Full - {b:<26}: {d:+.3f} 95%CI=[{lo:+.3f},{hi:+.3f}]")
    d, lo, hi = paired_bootstrap(success[full], success[dfv], 5000, SEED)
    print(f"  Full - {'DFV-R (CLIP-Mono)':<26}: {d:+.3f} 95%CI=[{lo:+.3f},{hi:+.3f}]")

    print("\n[4] 延迟与算力（慢环/快环拆分）")
    print(f"{'method':<26}{'fast(ms)':>10}{'slow(ms)':>10}{'eff/ctrl(ms)':>14}")
    for m in METHODS:
        lf, ls = base_lat[m]
        eff = lf + (0.12 * ls if ls > 0 else 0.0)
        print(f"{m:<26}{lf:>10.1f}{ls:>10.1f}{eff:>14.1f}")

    print("\n[5] MCB 闭式跨语言对齐验证 (top-1 retrieval)")
    enc = non_square_encoder_check(np.random.default_rng(SEED + 7))
    for lang, (raw, aligned) in enc.items():
        print(f"  {lang}: random_proj={raw:.1%} -> aligned_W={aligned:.1%}")

    print("\n[6] 消融（相对 Full 的单因素移除）")
    print(f"  w/o MLLM  : {success['DFV-R + MCB (w/o MLLM)'].mean():.1%} (Full {success[full].mean():.1%})")
    print(f"  w/o MCB   : {success['M3L-DFV w/o MCB'].mean():.1%}")
    print(f"  w/o Gate  : {success['M3L-DFV w/o Gate'].mean():.1%}  unsafe={unsafe_mat['M3L-DFV w/o Gate'].mean():.1%}")
    print(f"  w/o Flow* : (MLLM-Only slow) {success['MLLM-Only (Slow)'].mean():.1%}, lat={base_lat['MLLM-Only (Slow)'][0]:.0f}ms")
    print(f"  code-switch success: Full={success[full][is_cs].mean():.1%} vs DFV-R={success[dfv][is_cs].mean():.1%}")
    print(f"\nTotal wall-time: {time.time()-t0:.2f}s")


if __name__ == "__main__":
    main()
