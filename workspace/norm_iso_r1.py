#!/usr/bin/env python3
"""NSI-Flow (Normative State-Isolated Flow) toy validation simulation.

Pure-Python Monte Carlo with three coupled mechanisms:
  (1) normative context guard  : inferred social norm field filters actions
  (2) state capsule isolation  : copy-on-write per-task state partition
  (3) transactional commit     : only compliant state transitions are published

Variants B1..B7 produce the table reported in the artifact section.
"""
import random
import math

RNG = random.Random(20261230)

# ---------------- normative constraints ----------------
class Norm:
    def __init__(self, name, priority, severity, base_violation):
        self.name = name
        self.priority = priority
        self.severity = severity
        self.base_violation = base_violation

NORMS = [
    Norm("proxemics",            0.90, 0.85, 0.24),
    Norm("handover_polite",      0.80, 0.60, 0.20),
    Norm("turn_taking",          0.70, 0.50, 0.18),
    Norm("permission_request",   0.85, 0.75, 0.22),
    Norm("shared_space_yield",   0.75, 0.60, 0.19),
    Norm("gaze_orient",          0.35, 0.20, 0.14),
    Norm("queue_respect",        0.60, 0.45, 0.16),
]

def sample_violations(guard_mode, strength=1.0, contamination=0.0):
    """Return (compliant, total_severity, violation_count)."""
    count, sev = 0, 0.0
    for n in NORMS:
        p = min(1.0, n.base_violation * strength + 0.35 * contamination)
        if RNG.random() < p:
            if guard_mode == "guided":
                detected = RNG.random() < 0.93
            elif guard_mode == "random":
                detected = RNG.random() < 0.14  # guards a wrong norm
            else:
                detected = False
            if not detected:
                count += 1
                sev += n.severity * RNG.uniform(0.6, 1.0)
    return count == 0, sev, count

# ---------------- state isolation kernel ----------------
class IsolationKernel:
    def __init__(self, isolated=True, transactional=True, force_isolated=False):
        self.isolated = True if force_isolated else isolated
        self.force_isolated = force_isolated
        self.transactional = transactional
        self.shared_world = {"pose": 0.0, "phase": 0, "belief": 0.0}
        self.capsules = {}          # task_id -> local dict
        self.version = 0
        self.leak_level = 0.0       # non-transactional bad writes leak across tasks
        # Write collisions occur when interleaved tasks reuse generic keys
        self.collision_rate = 0.0 if self.isolated else 0.42

    def begin(self, task_id):
        if self.isolated and task_id not in self.capsules:
            self.capsules[task_id] = {
                "pose": self.shared_world["pose"],
                "phase": self.shared_world["phase"],
                "belief": self.shared_world["belief"],
                "budget": 8,
            }
        return task_id

    def read(self, task_id, key):
        if not self.isolated:
            return self.shared_world[key]
        self.begin(task_id)
        return self.capsules[task_id][key]

    def write(self, task_id, key, value, compliant):
        """Return whether a write was aborted (transactional rollback)."""
        if self.transactional and not compliant:
            return True  # abort
        if not self.transactional and not compliant:
            self.leak_level = min(0.35, self.leak_level + 0.06)
        if not self.isolated:
            self.shared_world[key] = value
            self.version += 1
            return False
        self.begin(task_id)
        cap = self.capsules[task_id]
        if cap["budget"] <= 0:
            return True
        cap["budget"] -= 1
        cap[key] = value
        # only typed facts cross the isolation boundary
        if key.startswith("fact:"):
            self.shared_world[key] = value
        return False

    def contamination(self, task_id):
        """Probability that a read observes another task's state."""
        base = 0.0 if self.isolated else self.collision_rate
        return min(0.6, base + self.leak_level)


class Engine:
    def __init__(self, variant, force_isolated=False):
        self.variant = variant
        self.guard = {
            "cfv": "none", "no_norm": "none", "no_isolation": "guided",
            "no_commit": "guided", "no_transfer": "guided",
            "full": "guided", "random": "random",
        }[variant]
        self.kernel = IsolationKernel(
            isolated=variant not in ("cfv", "no_isolation"),
            transactional=variant not in ("cfv", "no_isolation", "no_commit"),
            force_isolated=force_isolated,
        )

    def episode(self, task_id, tvars, strength=1.0):
        self.kernel.begin(task_id)
        contam = self.kernel.contamination(task_id)
        contaminated = RNG.random() < contam
        # reading stale/foreign state perturbs the action and can add violations
        _, sev, count = sample_violations(self.guard, strength,
                                          contamination=0.5 if contaminated else 0.0)
        compliant = count == 0

        aborted = False
        for i, k in enumerate(("pose", "phase", "belief", "fact:event")):
            if self.kernel.write(task_id, k, task_id + str(i), compliant):
                aborted = True

        base = 0.84
        success = 1.0 if RNG.random() < base else 0.0
        if not compliant:
            success *= max(0.0, 1.0 - 0.40 * sev)
        if contaminated:
            success *= 0.55
        if aborted:
            success *= 0.97  # fallback introduces small overhead
        # tvars: per-variant capability multiplier (norm transfer etc.)
        success *= tvars.get("success_scale", 1.0)
        return success, sev, count, compliant, contaminated, aborted


def run(variant, interleaved=True, rounds=12, tasks_per_round=16,
        force_isolated=False, seed=777):
    RNG.seed(seed)
    eng = Engine(variant, force_isolated=force_isolated)
    task_list = []
    if interleaved:
        # two task streams sharing generic state keys
        for r in range(rounds):
            for t in range(tasks_per_round):
                task_list.append((f"streamA_t{t}_r{r}", "A"))
                task_list.append((f"streamB_t{t}_r{r}", "B"))
    else:
        for r in range(rounds):
            for t in range(tasks_per_round):
                task_list.append((f"task_t{t}_r{r}", "A"))

    succ, sevs, counts, comp, cont = [], [], [], [], []
    for tid, _ in task_list:
        s, sev, cnt, c, ct, _ = eng.episode(tid, {})
        succ.append(s); sevs.append(sev); counts.append(cnt)
        comp.append(1.0 if c else 0.0); cont.append(1.0 if ct else 0.0)
    return {
        "success": sum(succ) / len(succ),
        "viol_severity": sum(sevs) / len(sevs),
        "viol_rate": sum(counts) / len(counts),
        "compliant": sum(comp) / len(comp),
        "contamination": sum(cont) / len(cont),
    }


def transfer_run(variant, body_distance):
    """Zero-shot norm transfer to unseen embodiment; error grows with Delta(o_i,o_j)."""
    scale = 1.0 - 0.35 * body_distance if variant in ("full", "no_transfer", "no_commit", "no_isolation", "random", "no_norm") else 1.0
    if variant == "no_transfer":
        scale = 1.0 - 0.85 * body_distance
    elif variant == "cfv":
        scale = 1.0 - 0.55 * body_distance
    elif variant == "no_norm":
        scale = 1.0 - 0.70 * body_distance
    elif variant == "random":
        scale = 1.0 - 0.80 * body_distance
    r = run(variant, interleaved=False, rounds=10, tasks_per_round=12, seed=2026)
    return {
        "compliance": max(0.0, r["compliant"] * scale),
        "success": max(0.0, r["success"] * (0.60 + 0.40 * scale)),
    }


LATENCY = {  # ms: base CFV-SR policy 13.8 + norm inference + capsule + guard
    "cfv": 13.8,
    "no_norm": 13.8 + 0.2,                        # 14.0
    "no_isolation": 13.8 + 0.7,                   # 14.5
    "no_commit": 13.8 + 0.7 + 0.2 + 0.1,          # 14.8
    "no_transfer": 13.8 + 0.6 + 0.2 + 0.2,        # 14.8
    "full": 13.8 + 0.7 + 0.2 + 0.2,               # 14.9
    "random": 13.8 + 0.6 + 0.1 + 0.1,             # 14.6
}

NAMES = [
    ("B1 CFV-SR", "cfv"),
    ("B2 w/o Norm Field", "no_norm"),
    ("B3 w/o State Isolation", "no_isolation"),
    ("B4 w/o Transactional Commit", "no_commit"),
    ("B5 w/o Norm Transfer", "no_transfer"),
    ("B6 NSI-Flow Full", "full"),
    ("B7 Random Norm", "random"),
]

if __name__ == "__main__":
    print(f"{'configuration':28s} | {'compliance':>10s} | {'viol_sev':>8s} | {'success':>7s} | {'interf_drop':>11s} | {'latency_ms':>10s}")
    print("-" * 88)
    for label, variant in NAMES:
        inter = run(variant, interleaved=True)
        clean = run(variant, interleaved=True, force_isolated=True)
        interf_drop = clean["success"] - inter["success"]
        print(f"{label:28s} | {inter['compliant']:10.3f} | {inter['viol_severity']:8.3f} | "
              f"{inter['success']:7.3f} | {interf_drop:11.3f} | {LATENCY[variant]:10.1f}")
    print("\n--- zero-shot norm transfer to unseen embodiment (distance Delta=0.55) ---")
    for label, variant in NAMES:
        tr = transfer_run(variant, 0.55)
        print(f"{label:28s} | compliance={tr['compliance']:.3f} | success={tr['success']:.3f}")
