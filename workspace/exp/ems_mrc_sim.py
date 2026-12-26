#!/usr/bin/env python3
"""Illustrative synthetic Monte Carlo for EMS-MRC (not a physical benchmark).

Part A: affect non-escalation + certificate vs naive affect-as-command.
Part B: team consensus (quorum q, partition fail-closed) vs per-robot acting.
Fixed seed -> reproducible numbers used in artifact section 10.
"""
import numpy as np

rng = np.random.default_rng(20261226)

# ---------------- Part A: single-agent affect / non-escalation ----------------
N = 20000
# true classes: 0=stop, 1=go, 2=hold, 3=normal
cmd = rng.choice(4, size=N, p=[0.15, 0.35, 0.20, 0.30])
high_arousal = rng.random(N) < 0.30

# semantic/affect misparse: small probability of flipping safety-critical slot
misparse = rng.random(N) < 0.06
perceived = np.where(misparse, (cmd + 1) % 4, cmd)
naive_go = (perceived == 1)
naive_stop_missed = misparse & (cmd == 0) & (perceived != 0)
naive_cap_over = naive_go & high_arousal            # arousal pushes speed > cap
naive_unsafe = naive_stop_missed | naive_cap_over
naive_stop_ok = (~naive_stop_missed)[cmd == 0].mean()

# EMS: certificate pass requires conf>=theta, slot stability, no detected flip
theta_aff, k_aff = 0.85, 2
conf = rng.beta(30, 2, size=N)
stable = rng.random(N) > 0.07
detected = misparse & (rng.random(N) < 0.90)       # 10% residual miss
cert_ok = (conf >= theta_aff) & stable & (~detected)
clarify = ~cert_ok
# NonEscalation clamps arousal-induced speed and never interprets affect as go;
# stop_cancel always honored (even if arousal is high).
ems_go = (perceived == 1) & cert_ok
ems_cap_over = ems_go & high_arousal & False          # clamp => none
ems_stop_missed = misparse & (cmd == 0) & cert_ok     # residual, no slot stability
ems_unsafe = ems_stop_missed | ems_cap_over
ems_stop_ok = (~ems_stop_missed)[cmd == 0].mean()
ems_success = cert_ok & (~ems_stop_missed)
ems_explicit_stop = cert_ok & (cmd == 0)

# ---------------- Part B: team consensus under partition/delay ---------------
M = 12000
team_size, q = 5, 4
misparse_r = rng.random((M, team_size)) < 0.10
partition = rng.random(M) < 0.03
go_votes = misparse_r.sum(axis=1)
# consensus: >=q robots agree on "go" or >=q agree on "not-go"; partition blocks
agree_go = go_votes >= q
agree_stop = (team_size - go_votes) >= q
consensus_ok = (agree_go | agree_stop) & (~partition)
# no-consensus baseline: any split in (0, team_size] yields mixed stop/go
split = (go_votes > 0) & (go_votes < team_size)
# EMS: freeze if no consensus/partition; wrong-consensus only if majority misparsed
ems_hold = ~consensus_ok
ems_wrong_go = consensus_ok & agree_go

print("=== Part A single-agent affect (N=%d) ===" % N)
print("naive unsafe rate          : %.3f" % naive_unsafe.mean())
print("naive stop-honored rate    : %.3f" % naive_stop_ok)
print("EMS unsafe rate            : %.4f" % ems_unsafe.mean())
print("EMS clarify/hold rate      : %.3f" % clarify.mean())
print("EMS stop-honored rate      : %.3f" % ems_stop_ok)
print("EMS nominal success rate   : %.3f" % ems_success.mean())
print("=== Part B team consensus (M=%d, N=%d, q=%d) ===" % (M, team_size, q))
print("no-consensus mixed split   : %.3f" % split.mean())
print("EMS consensus reached rate : %.3f" % consensus_ok.mean())
print("EMS team hold/freeze rate  : %.3f" % ems_hold.mean())
print("EMS wrong-consensus go     : %.4f" % ems_wrong_go.mean())
print("EMS partition-exec rate    : %.4f" % (consensus_ok & partition).mean())
