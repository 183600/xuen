#!/usr/bin/env python3
"""AEGIS 机制自检：多端口状态隔离 canary + 副作用账本提交门（合成玩具，不是真机/官方榜单结果）。"""
import random
from collections import defaultdict

SEED = 20261230


def sim_isolation(trials=500, n_ports=4, steps=8, seed=SEED):
    rng = random.Random(seed)
    shared_errors = 0
    shared_steps = 0
    isolated_errors = 0
    isolated_steps = 0
    stale_accept = 0
    stale_total = 0
    reset_clobber = 0
    reset_total = 0

    for _ in range(trials):
        tasks = [rng.randrange(32) for _ in range(n_ports)]
        gens = [0] * n_ports
        # shared server: one global history, one global gen (buggy)
        shared_hist = []
        shared_gen = 0
        # isolated server: per-(port, gen) history, per-port gen
        iso_hist = defaultdict(list)
        iso_gen = [0] * n_ports

        events = []
        for p in range(n_ports):
            for s in range(steps):
                events.append((p, "step", s))
            events.append((p, "reset", 0))
            events.append((p, "stale", 0))
        rng.shuffle(events)

        for p, kind, s in events:
            if kind == "reset":
                # a reset on p should not clear other ports
                reset_total += 1
                before = len(shared_hist)
                shared_hist.clear()  # buggy global reset
                if before > 0:
                    reset_clobber += 1
                shared_gen += 1
                iso_gen[p] += 1
                iso_hist[(p, iso_gen[p])] = []
            elif kind == "step":
                shared_steps += 1
                shared_hist.append(tasks[p])
                # buggy shared policy reads global history; use oldest entry as
                # a proxy for a stale/wrong episode context
                pred = shared_hist[0]
                if pred != tasks[p]:
                    shared_errors += 1

                isolated_steps += 1
                iso_hist[(p, iso_gen[p])].append(tasks[p])
                pred_i = iso_hist[(p, iso_gen[p])][0]
                if pred_i != tasks[p]:
                    isolated_errors += 1
            elif kind == "stale":
                # delayed get_action from previous generation arrives after reset
                stale_total += 1
                if shared_gen > 0:  # no per-request generation check -> accepted
                    stale_accept += 1

    return {
        "shared_contamination_rate": shared_errors / max(shared_steps, 1),
        "isolated_contamination_rate": isolated_errors / max(isolated_steps, 1),
        "global_reset_clobber_rate": reset_clobber / max(reset_total, 1),
        "stale_generation_accept_rate_without_token": stale_accept / max(stale_total, 1),
    }


def sim_ledger(trials=3000, seed=SEED):
    rng = random.Random(seed + 1)
    isolated_clean = 0
    transcript_clean = 0
    ledger_clean = 0

    for _ in range(trials):
        n_sub = rng.randint(4, 8)
        protected = []  # list of goal tokens
        debt = set()    # open container / appliance on / hand full
        violated = False
        # isolated: no handoff, each worker only sees own subtask; cannot know
        # prior protected results or debts -> only trivially succeeds if no
        # side effects ever occur
        iso_debt = set()
        iso_viol = False
        tr_debt = set()
        tr_viol = False
        for i in range(n_sub):
            g = f"g{i}"
            # later subtask may disturb an earlier protected result
            will_violate = len(protected) > 0 and rng.random() < 0.35
            new_debt = rng.random() < 0.5
            # isolated worker
            if will_violate:
                iso_viol = True
            if new_debt:
                iso_debt.add(f"d{i}")
            # transcript worker sees prior text; can avoid some disturbances and
            # clear some debts, but has no exact check
            if will_violate and rng.random() > 0.65:
                tr_viol = True
            if rng.random() < 0.5:
                tr_debt.add(f"d{i}")
            tr_debt = {d for d in tr_debt if rng.random() < 0.35}

            protected.append(g)
            debt.add(f"d{i}")
            if will_violate:
                violated = True

            # SEL: ledger records effects, protected results; commit gate flags
            # debt/violation; worker repairs flagged items with bounded success
            if violated:
                if rng.random() < 0.82:
                    violated = False
                elif len(protected) >= 2 and rng.random() < 0.5:
                    # repair can restore a displaced protected result
                    violated = False
            debt = {d for d in debt if rng.random() > 0.84}

        if not iso_debt and not iso_viol:
            isolated_clean += 1
        if not tr_debt and not tr_viol:
            transcript_clean += 1
        if not debt and not violated:
            ledger_clean += 1

    return {
        "isolated_clean_success": isolated_clean / trials,
        "transcript_clean_success": transcript_clean / trials,
        "ledger_clean_success": ledger_clean / trials,
        "isolated_clean_debt_or_violation_rate": 1 - isolated_clean / trials,
    }


def main():
    iso = sim_isolation()
    led = sim_ledger()
    print("== 1. multi-port state-isolation canary (synthetic) ==")
    for k, v in iso.items():
        print(f"{k}: {v:.4%}")
    print("\n== 2. side-effect-ledger commit gate (synthetic) ==")
    for k, v in led.items():
        print(f"{k}: {v:.4%}")


if __name__ == "__main__":
    main()
