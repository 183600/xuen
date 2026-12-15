"""U-C1 toy mechanism check: interaction-trace distillation + learning-to-defer.

Inspiration words: 人机交互 (HCI) / 模型蒸馏 (distillation).

B-level mechanism check, NOT a robot result.

Story: at deployment a fast causal student executes chunks; a slow but capable
teacher (offline deliberation / I1-I2 slow channel / remote VLA) may be queried
at a cost rho (latency + interruption discontinuity = the S6 credibility price).
We ask three questions:

  (a) does distilling the slow teacher into the student ("distilled") shift the
      success/interface-cost frontier for free?
  (b) is a *calibrated* deferral head (trained on student failure, i.e. distilled
      knowledge of "when I am wrong") better than naively imitating the human
      operator's intervention traces from the 32k demos ("human-imitation")?
  (c) how does the optimal deferral rate move with the interruption price rho?

Latent per-step difficulty d in [0,1] drives: student error, human intervention
propensity, and a noisy observable proxy (student action entropy / contact phase).
Teacher correctness ~ P_TEACHER. Deferring replaces the student action by the
teacher action but pays rho. Utility = success - rho * defer_rate.
"""
import json
import os

import numpy as np
from scipy.optimize import minimize

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "ubc1_defer_results.json")

N_TASKS = 32
T = 40
EVAL_SEEDS = range(200)
CAL_SEEDS = range(120, 140)          # disjoint from eval
P_TEACHER = 0.985
CONTACT_FRAC = 0.35
DISTILL_RETENTION = 0.55             # distilled student keeps 55% of residual error
PROXY_SIGMA = 0.12
RHO_GRID = [0.10, 0.20, 0.30, 0.40, 0.50]
BUDGET_GRID = [0.0, 0.02, 0.05, 0.10, 0.20, 0.40]


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


def sample_difficulty(rng):
    """32 tasks x T steps of latent difficulty, with task- and contact-level terms."""
    task_d = rng.beta(2.0, 3.0, size=(N_TASKS, 1))
    step_d = rng.beta(1.5, 2.5, size=(N_TASKS, T))
    contact = (rng.random((N_TASKS, T)) < CONTACT_FRAC).astype(float)
    d = 0.45 * task_d + 0.40 * step_d + 0.15 * contact + 0.15 * contact * step_d
    return np.clip(d, 0.0, 1.0)


def p_fast(d):
    return sigmoid(3.2 * (0.52 - d))


def p_student(d, distilled):
    p = p_fast(d)
    if distilled:
        p = 1.0 - (1.0 - p) * DISTILL_RETENTION
    return p


def p_human_intervene(d):
    return sigmoid(4.0 * (d - 0.45))


class Logistic:
    """1-D logistic regression: p = sigmoid(a*x + b)."""

    def __init__(self, x, y, l2=1e-3):
        self.mu = float(np.mean(x))
        self.sd = float(np.std(x) + 1e-9)
        z = (x - self.mu) / self.sd
        X = np.column_stack([z, np.ones_like(z)])

        def nll(w):
            t = X @ w
            return np.mean(np.logaddexp(0.0, t) - y * t) + l2 * w[0] ** 2

        def grad(w):
            t = X @ w
            g = X.T @ (sigmoid(t) - y) / len(y)
            g[0] += 2.0 * l2 * w[0]
            return g

        res = minimize(nll, np.zeros(2), jac=grad, method="L-BFGS-B")
        self.w = res.x

    def __call__(self, x):
        z = (x - self.mu) / self.sd
        return sigmoid(self.w[0] * z + self.w[1])


def calibration_data(distilled):
    """Student failure outcomes + observable proxy, disjoint from eval seeds."""
    rng = np.random.default_rng(20261215 + (1 if distilled else 0))
    d = sample_difficulty(rng)
    proxy = np.clip(d + rng.normal(0.0, PROXY_SIGMA, size=d.shape), 0.0, 1.0)
    correct = rng.random(d.shape) < p_student(d, distilled)
    return proxy.ravel(), (~correct).astype(float).ravel()


def human_trace_data():
    rng = np.random.default_rng(777)
    d = sample_difficulty(rng)
    proxy = np.clip(d + rng.normal(0.0, PROXY_SIGMA, size=d.shape), 0.0, 1.0)
    intervene = (rng.random(d.shape) < p_human_intervene(d)).astype(float)
    return proxy.ravel(), intervene.ravel()


def evaluate(rng, defer_fn, distilled):
    d = sample_difficulty(rng)
    proxy = np.clip(d + rng.normal(0.0, PROXY_SIGMA, size=d.shape), 0.0, 1.0)
    student_ok = rng.random(d.shape) < p_student(d, distilled)
    teacher_ok = rng.random(d.shape) < P_TEACHER
    defer = defer_fn(proxy, d)
    ok = np.where(defer, teacher_ok, student_ok)
    return {
        "step_success": float(ok.mean()),
        "task_success": float(ok.all(axis=1).mean()),
        "task_success_90": float((ok.mean(axis=1) >= 0.9).mean()),
        "defer_rate": float(defer.mean()),
        "unnecessary_defer": float((defer & student_ok).mean()),
        "missed_failure": float((~defer & ~student_ok).mean()),
        "student_alone": float(student_ok.mean()),
    }


def evaluate_budget(rng, score_fn, distilled, budget):
    d = sample_difficulty(rng)
    proxy = np.clip(d + rng.normal(0.0, PROXY_SIGMA, size=d.shape), 0.0, 1.0)
    student_ok = rng.random(d.shape) < p_student(d, distilled)
    teacher_ok = rng.random(d.shape) < P_TEACHER
    score = score_fn(proxy, d)
    if budget <= 0.0:
        defer = np.zeros_like(d, dtype=bool)
    else:
        thr = np.quantile(score, 1.0 - budget)
        defer = score >= thr
    ok = np.where(defer, teacher_ok, student_ok)
    return {
        "step_success": float(ok.mean()),
        "task_success_90": float((ok.mean(axis=1) >= 0.9).mean()),
        "defer_rate": float(defer.mean()),
    }


def main():
    # heads
    cal_fast_x, cal_fast_y = calibration_data(False)
    cal_dist_x, cal_dist_y = calibration_data(True)
    head_fast = Logistic(cal_fast_x, cal_fast_y)
    head_dist = Logistic(cal_dist_x, cal_dist_y)
    hum_x, hum_y = human_trace_data()
    head_human = Logistic(hum_x, hum_y)

    # a fixed threshold on the *raw* human-intervention head ("imitate the demo")
    human_thr = 0.5

    rows = {}
    for rho in RHO_GRID:
        tau = max(0.0, 1.0 - P_TEACHER + rho)   # defer iff p_fail > tau
        policies = {
            "fast": (lambda pr, d, _h=head_fast: np.zeros_like(d, dtype=bool), False),
            "distilled": (lambda pr, d, _h=head_dist: np.zeros_like(d, dtype=bool), True),
            "defer_fast_calibrated": (
                lambda pr, d, _h=head_fast, _t=tau: _h(pr) > _t, False),
            "defer_distilled_calibrated": (
                lambda pr, d, _h=head_dist, _t=tau: _h(pr) > _t, True),
            "defer_fast_human_imitation": (
                lambda pr, d, _h=head_human, _t=human_thr: _h(pr) > _t, False),
            "defer_oracle": (
                lambda pr, d, _t=tau, _dist=False: p_student(d, False) > _t, False),
        }
        agg = {}
        for name, (fn, distilled) in policies.items():
            rs = [evaluate(np.random.default_rng(9000 + 13 * s + int(rho * 1000)),
                            fn, distilled) for s in EVAL_SEEDS]
            m = {k: float(np.mean([r[k] for r in rs])) for k in rs[0]}
            m["utility"] = m["step_success"] - rho * m["defer_rate"]
            agg[name] = m
        rows[f"rho={rho:.2f}"] = agg

    budget_rows = {}
    score_fns = {
        "fast_calibrated": (lambda pr, d, _h=head_fast: _h(pr), False),
        "distilled_calibrated": (lambda pr, d, _h=head_dist: _h(pr), True),
        "fast_human_imitation": (lambda pr, d, _h=head_human: _h(pr), False),
        "fast_oracle": (lambda pr, d: 1.0 - p_student(d, False), False),
        "distilled_oracle": (lambda pr, d: 1.0 - p_student(d, True), True),
    }
    for budget in BUDGET_GRID:
        agg = {}
        for name, (fn, distilled) in score_fns.items():
            rs = [evaluate_budget(np.random.default_rng(9100 + 17 * s + int(budget * 1000)),
                                  fn, distilled, budget) for s in EVAL_SEEDS]
            agg[name] = {k: float(np.mean([r[k] for r in rs])) for k in rs[0]}
        budget_rows[f"budget={budget:.2f}"] = agg

    payload = {
        "assumptions": {
            "n_tasks": N_TASKS, "steps": T, "eval_seeds": len(list(EVAL_SEEDS)),
            "p_teacher": P_TEACHER, "distill_retention": DISTILL_RETENTION,
            "proxy_sigma": PROXY_SIGMA, "rho_grid": RHO_GRID,
            "human_threshold": human_thr, "budget_grid": BUDGET_GRID,
        },
        "results": rows,
        "budget_results": budget_rows,
        "note": "toy mechanism check; not a robot result",
    }
    with open(OUT, "w") as f:
        json.dump(payload, f, indent=2)
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
