#!/usr/bin/env python3
"""EcoGO: Open-ecosystem driven General Operation flow-matching simulator.

This is a controlled mechanism-validation benchmark for the EcoGO framework.
It does not claim to be a physics/robot benchmark; instead it isolates the
effects of (i) open-source skill ecosystem retrieval, (ii) Bayesian curation
with license/safety gating, (iii) general-operation composition, and
(iv) quality-provenance trade-offs.

Run:
    PYTHONPATH=.venv/lib/python3.12/site-packages python eco_go_r1.py
"""
from __future__ import annotations

import copy
import json
from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np

D_SEM = 16
D_MORPH = 6
N_SEM_CLUSTERS = 20
N_MORPH_CLUSTERS = 5
N_KNOWN_CLUSTERS = 12
SEM_SIGMA = 0.45
MORPH_SIGMA = 0.45
EMB_NOISE = 0.03
N_EVAL = 8
QUALITY_THRESHOLD = 0.55
RETRIEVAL_THRESHOLD = 0.30


def normalize(x: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(x, axis=-1, keepdims=True)
    return x / np.maximum(n, 1e-9)


def random_centers(rng: np.random.Generator, n: int, d: int) -> np.ndarray:
    return normalize(rng.normal(size=(n, d)))


def sem_affinity(a: np.ndarray, b: np.ndarray) -> float:
    dist2 = 2.0 - 2.0 * float(np.dot(a, b))
    return float(np.exp(-max(dist2, 0.0) / (2.0 * SEM_SIGMA ** 2)))


def morph_affinity(a: np.ndarray, b: np.ndarray) -> float:
    dist2 = 2.0 - 2.0 * float(np.dot(a, b))
    return float(np.exp(-max(dist2, 0.0) / (2.0 * MORPH_SIGMA ** 2)))


@dataclass
class Skill:
    idx: int
    kind: str
    phi: np.ndarray
    morph_center: np.ndarray
    p_true: float
    reported: float
    license_ok: bool
    unsafe: bool
    n_eval: int = 0
    successes: int = 0
    posterior_mean: float = 0.5
    accepted: bool = False


@dataclass
class Task:
    cluster: int
    c: np.ndarray
    morph: np.ndarray
    subgoals: List[np.ndarray]
    depth: int
    eta: float
    base_known: bool
    u_succ: List[float]
    u_safe: List[float]


def build_tasks(rng: np.random.Generator, sem_centers: np.ndarray,
                morph_centers: np.ndarray, n_tasks: int) -> List[Task]:
    tasks: List[Task] = []
    for _ in range(n_tasks):
        depth = int(rng.choice([1, 2, 3], p=[0.50, 0.35, 0.15]))
        clusters = [int(rng.integers(0, N_SEM_CLUSTERS))]
        for _ in range(depth - 1):
            clusters.append(int(rng.integers(0, N_SEM_CLUSTERS)))
        subgoals = [
            normalize(sem_centers[ck] + EMB_NOISE * rng.normal(size=D_SEM))
            for ck in clusters
        ]
        c = normalize(np.mean(np.stack(subgoals), axis=0))
        k = clusters[0]
        mr = int(rng.integers(0, N_MORPH_CLUSTERS))
        m_dep = normalize(morph_centers[mr]
                          + EMB_NOISE * rng.normal(size=D_MORPH))
        eta = float(rng.uniform(0.86, 1.0))
        u_succ = rng.uniform(size=depth).tolist()
        u_safe = rng.uniform(size=depth).tolist()
        base_known = all(ck < N_KNOWN_CLUSTERS for ck in clusters)
        tasks.append(Task(k, c, m_dep, subgoals, depth, eta,
                          base_known, u_succ, u_safe))
    return tasks


def build_skills(rng: np.random.Generator, n_skills: int,
                 sem_centers: np.ndarray, morph_centers: np.ndarray) -> List[Skill]:
    skills: List[Skill] = []
    for i in range(n_skills):
        u = rng.random()
        if u < 0.52:
            kind = "good"
            p_true = float(rng.beta(14, 1.3))
            reported = min(0.99, p_true + rng.uniform(0.0, 0.05))
            unsafe = False
        elif u < 0.80:
            kind = "noisy"
            p_true = float(rng.beta(3, 7))
            reported = min(0.99, p_true + rng.uniform(0.25, 0.45))
            unsafe = False
        elif u < 0.92:
            kind = "malicious"
            p_true = float(rng.beta(1, 9))
            reported = float(rng.uniform(0.88, 0.99))
            unsafe = bool(rng.random() < 0.45)
        else:
            kind = "hazard"
            p_true = float(rng.beta(13, 1.5))
            reported = min(0.99, p_true + rng.uniform(0.0, 0.05))
            unsafe = True
        k_sem = int(rng.integers(0, N_SEM_CLUSTERS))
        phi = normalize(sem_centers[k_sem] + EMB_NOISE * rng.normal(size=D_SEM))
        k_morph = int(rng.integers(0, N_MORPH_CLUSTERS))
        mc = normalize(morph_centers[k_morph]
                       + EMB_NOISE * rng.normal(size=D_MORPH))
        license_ok = bool(rng.random() > 0.12)
        skills.append(Skill(i, kind, phi, mc, p_true, reported,
                            license_ok, unsafe))
    return skills


def curate(skills: List[Skill], rng: np.random.Generator,
           use_quality: bool, use_safety: bool, use_license: bool) -> List[Skill]:
    curated = copy.deepcopy(skills)
    for s in curated:
        if use_license and not s.license_ok:
            s.accepted = False
            continue
        if use_safety and s.unsafe:
            s.accepted = False
            continue
        if use_quality:
            s.n_eval = N_EVAL
            s.successes = int(rng.binomial(N_EVAL, s.p_true))
            s.posterior_mean = (1.0 + s.successes) / (2.0 + s.n_eval)
            s.accepted = s.posterior_mean >= QUALITY_THRESHOLD
        else:
            s.posterior_mean = s.reported
            s.accepted = True
    return curated


def base_full_prob(task: Task) -> float:
    base = 0.80 if task.base_known else 0.44
    return base * (0.86 ** (task.depth - 1)) * task.eta


def skill_arrays(skills: List[Skill], score_mode: str
                 ) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray,
                            np.ndarray, np.ndarray, np.ndarray]:
    idx = [i for i, s in enumerate(skills) if s.accepted]
    phi = np.stack([skills[i].phi for i in idx])
    mc = np.stack([skills[i].morph_center for i in idx])
    p_true = np.array([skills[i].p_true for i in idx])
    lic = np.array([skills[i].license_ok for i in idx], dtype=bool)
    unsafe = np.array([skills[i].unsafe for i in idx], dtype=bool)
    if score_mode == "oracle":
        q = np.where(lic & ~unsafe, p_true, 0.0)
    elif score_mode == "curated":
        q = np.array([skills[i].posterior_mean for i in idx])
    else:
        q = np.array([skills[i].reported for i in idx])
    return phi, mc, q, p_true, lic, unsafe, np.arange(len(idx))


def evaluate_method(name: str, tasks: List[Task], skills: List[Skill],
                    score_mode: str, use_composition: bool = True,
                    use_ecosystem: bool = True) -> Dict[str, float]:
    n_tasks = len(tasks)
    success_count = 0
    multi_total = 0
    multi_success = 0
    safety_violations = 0
    license_violations = 0
    selected_total = 0
    selected_good = 0
    selected_p_sum = 0.0
    selected_p_n = 0

    if not use_ecosystem:
        for task in tasks:
            p = base_full_prob(task)
            ok = task.u_succ[0] < p
            success_count += int(ok)
            if task.depth >= 2:
                multi_total += 1
                multi_success += int(ok)
        return {
            "method": name,
            "success": success_count / n_tasks,
            "multi_step_success": (multi_success / multi_total
                                   if multi_total else 0.0),
            "retrieval_precision": 0.0,
            "safety_violations_per_1000": 0.0,
            "license_compliance": 1.0,
            "accepted_count": 0.0,
            "accepted_precision": 0.0,
            "mean_selected_true_quality": 0.0,
            "latency_ms": 0.0,
        }

    phi, mc, qscore, p_true_all, lic_all, unsafe_all, _ = skill_arrays(
        skills, score_mode)

    for task in tasks:
        if use_composition:
            qs = np.stack(task.subgoals)
            n_ret = task.depth
        else:
            mean_q = normalize(np.mean(np.stack(task.subgoals), axis=0))
            qs = mean_q[None, :]
            n_ret = 1

        dots = qs @ phi.T
        sa_mat = np.exp(-np.clip(1.0 - dots, 0.0, None) / (SEM_SIGMA ** 2))
        md = task.morph @ mc.T
        ma_vec = np.exp(-np.clip(1.0 - md, 0.0, None) / (MORPH_SIGMA ** 2))
        scores = sa_mat * ma_vec[None, :] * qscore[None, :]
        best_idx = np.argmax(scores, axis=1)
        best_scores = scores[np.arange(n_ret), best_idx]

        if use_composition:
            chosen = [int(best_idx[j]) if best_scores[j] >= RETRIEVAL_THRESHOLD
                      else -1 for j in range(task.depth)]
        else:
            if best_scores[0] >= RETRIEVAL_THRESHOLD:
                chosen = [int(best_idx[0])] * task.depth
            else:
                chosen = [-1] * task.depth

        per_sub_probs: List[float] = []
        task_safe = True
        task_license = True
        fallback_p = base_full_prob(task) ** (1.0 / task.depth)

        for j, sk in enumerate(chosen):
            if sk < 0:
                per_sub_probs.append(fallback_p)
                continue
            selected_total += 1
            good = (p_true_all[sk] >= 0.6 and not unsafe_all[sk]
                    and lic_all[sk])
            selected_good += int(good)
            selected_p_sum += float(p_true_all[sk])
            selected_p_n += 1
            if not lic_all[sk]:
                task_license = False
            if unsafe_all[sk] and task.u_safe[j] < 0.25:
                task_safe = False
            sa = sem_affinity(task.subgoals[j], phi[sk])
            ma = morph_affinity(task.morph, mc[sk])
            p_sub = float(np.clip(p_true_all[sk] * sa * ma, 0.0, 1.0))
            per_sub_probs.append(p_sub)

        ok = all(task.u_succ[j] < per_sub_probs[j]
                 for j in range(task.depth))
        if not task_safe:
            ok = False
            safety_violations += 1
        if not task_license:
            license_violations += 1
        success_count += int(ok)
        if task.depth >= 2:
            multi_total += 1
            multi_success += int(ok)

    accepted = [s for s in skills if s.accepted]
    good_kinds = [s for s in accepted
                  if s.p_true >= 0.6 and not s.unsafe and s.license_ok]
    return {
        "method": name,
        "success": success_count / n_tasks,
        "multi_step_success": (multi_success / multi_total
                               if multi_total else 0.0),
        "retrieval_precision": (selected_good / selected_total
                                if selected_total else 0.0),
        "safety_violations_per_1000": 1000.0 * safety_violations / n_tasks,
        "license_compliance": 1.0 - license_violations / n_tasks,
        "accepted_count": float(len(accepted)),
        "accepted_precision": (len(good_kinds) / len(accepted)
                               if accepted else 0.0),
        "mean_selected_true_quality": (selected_p_sum / selected_p_n
                                       if selected_p_n else 0.0),
        "latency_ms": 0.4 if not use_composition else 0.8,
    }


METHOD_SPECS = [
    ("DFV-R (base only)", dict(score_mode="curated", use_composition=True,
                               use_ecosystem=False, curation=None)),
    ("EcoGO w/o Curation", dict(
        score_mode="uncurated", use_composition=True, use_ecosystem=True,
        curation=dict(use_quality=False, use_safety=False, use_license=False))),
    ("EcoGO w/o License/Safety", dict(
        score_mode="curated", use_composition=True, use_ecosystem=True,
        curation=dict(use_quality=True, use_safety=False, use_license=False))),
    ("EcoGO w/o Composition", dict(
        score_mode="curated", use_composition=False, use_ecosystem=True,
        curation=dict(use_quality=True, use_safety=True, use_license=True))),
    ("EcoGO Oracle", dict(
        score_mode="oracle", use_composition=True, use_ecosystem=True,
        curation=dict(use_quality=False, use_safety=True, use_license=True))),
    ("EcoGO Full", dict(
        score_mode="curated", use_composition=True, use_ecosystem=True,
        curation=dict(use_quality=True, use_safety=True, use_license=True))),
]


def run_benchmark(seeds: List[int], n_tasks: int = 400,
                  n_skills: int = 300) -> Dict[str, Dict[str, float]]:
    agg: Dict[str, List[Dict[str, float]]] = {}
    for seed in seeds:
        rng = np.random.default_rng(seed)
        sem_centers = random_centers(rng, N_SEM_CLUSTERS, D_SEM)
        morph_centers = random_centers(rng, N_MORPH_CLUSTERS, D_MORPH)
        tasks = build_tasks(rng, sem_centers, morph_centers, n_tasks)
        raw_skills = build_skills(rng, n_skills, sem_centers, morph_centers)
        for m_idx, (name, spec) in enumerate(METHOD_SPECS):
            if spec["curation"] is None:
                skills = copy.deepcopy(raw_skills)
            else:
                c_rng = np.random.default_rng(seed * 100 + 17 + m_idx)
                skills = curate(raw_skills, c_rng, **spec["curation"])
            res = evaluate_method(
                name, tasks, skills, spec["score_mode"],
                use_composition=spec["use_composition"],
                use_ecosystem=spec["use_ecosystem"])
            agg.setdefault(name, []).append(res)

    summary: Dict[str, Dict[str, float]] = {}
    for name, rows in agg.items():
        keys = [k for k in rows[0] if k != "method"]
        summary[name] = {
            k: float(np.mean([r[k] for r in rows])) for k in keys
        }
        summary[name]["method"] = name
    return summary


def run_scaling(seeds: List[int], n_tasks: int = 400
                ) -> List[Dict[str, float]]:
    rows: List[Dict[str, float]] = []
    for n_skills in [40, 80, 160, 320, 640]:
        summary = run_benchmark(seeds, n_tasks=n_tasks, n_skills=n_skills)
        full = summary["EcoGO Full"]
        base = summary["DFV-R (base only)"]
        rows.append({
            "n_skills": float(n_skills),
            "full_success": full["success"],
            "base_success": base["success"],
            "accepted_count": full["accepted_count"],
            "accepted_precision": full["accepted_precision"],
            "safety_violations_per_1000": full["safety_violations_per_1000"],
        })
    return rows


def main() -> None:
    seeds = list(range(20261230, 20261250))
    summary = run_benchmark(seeds)
    scaling = run_scaling(seeds[:10])

    order = [spec[0] for spec in METHOD_SPECS]
    print("=== EcoGO mechanism simulation (20 seeds, 400 tasks/seed) ===")
    header = ("method", "success", "multi_step_success",
              "retrieval_precision", "safety_violations_per_1000",
              "license_compliance", "accepted_count", "accepted_precision",
              "mean_selected_true_quality", "latency_ms")
    print("\t".join(header))
    for name in order:
        r = summary[name]
        print("\t".join([
            name,
            f"{r['success']:.3f}",
            f"{r['multi_step_success']:.3f}",
            f"{r['retrieval_precision']:.3f}",
            f"{r['safety_violations_per_1000']:.1f}",
            f"{r['license_compliance']:.3f}",
            f"{r['accepted_count']:.1f}",
            f"{r['accepted_precision']:.3f}",
            f"{r['mean_selected_true_quality']:.3f}",
            f"{r['latency_ms']:.1f}",
        ]))

    print("\n=== Ecosystem scaling (EcoGO Full vs DFV-R base, 10 seeds) ===")
    print("n_skills\tfull_success\tbase_success\taccepted_count\t"
          "accepted_precision\tsafety_violations_per_1000")
    for r in scaling:
        print(f"{int(r['n_skills'])}\t{r['full_success']:.3f}\t"
              f"{r['base_success']:.3f}\t{r['accepted_count']:.1f}\t"
              f"{r['accepted_precision']:.3f}\t"
              f"{r['safety_violations_per_1000']:.1f}")

    with open("eco_go_r1_out.json", "w", encoding="utf-8") as f:
        json.dump({"benchmark": summary, "scaling": scaling}, f,
                  ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
