#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IRDA v1.2 — Intent-Recognition / Disturbance-Arbitration self-check (UniBot-V1 synthetic).

Builds on PARD-Stack v1.1 (previous round): event detector + recovery sub-automaton.
This round adds two-level intent handling:
  - interaction intent omega in {ACCIDENT, ASSIST, OPPOSE, GOAL_RELOC}
  - intent-conditioned arbitration of recovery (recover / accept / yield / re-target)
Only observations (object/goal/gripper positions + gripper state) are used at test time.
Pure 2-D synthetic mechanism check, not real-robot results.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import numpy as np

INTENTS = ("ACCIDENT", "ASSIST", "OPPOSE", "GOAL_RELOC")
PHASE_CREDIT = {"approach": 10, "grasp": 30, "lift": 15, "transport": 20, "place": 25}
CONTACT_R = 0.30
LIFT_STEPS = 5
MAX_STEPS = 85


# ===================== 1. Synthetic environment =====================
@dataclass
class Env:
    rng: np.random.Generator
    p_event: float = 0.0
    only_intent: Optional[str] = None
    max_steps: int = MAX_STEPS
    o: np.ndarray = None
    q: np.ndarray = None
    g: np.ndarray = None
    holding: bool = False
    raised: int = 0
    t: int = 0
    score: float = 0.0
    done: bool = False
    credit: set = field(default_factory=set)
    oppose_left: int = 0
    oppose_dir: np.ndarray = None
    true_events: List[Tuple[int, str, str, float]] = field(default_factory=list)
    frame_intent: Optional[str] = None

    def reset(self) -> None:
        self.o = self.rng.uniform(-2.5, 0.0, size=2)
        self.q = self.rng.uniform(1.5, 2.8, size=2)
        self.g = np.array([-3.0, -3.0])
        self.holding = False
        self.raised = 0
        self.t = 0
        self.score = 0.0
        self.done = False
        self.credit = set()
        self.oppose_left = 0
        self.oppose_dir = np.zeros(2)
        self.true_events = []
        self.frame_intent = None

    def _credit(self, ph: str) -> None:
        if ph not in self.credit:
            self.credit.add(ph)
            self.score += PHASE_CREDIT[ph]

    def observe(self) -> Dict[str, object]:
        return {
            "o": self.o.copy(),
            "q": self.q.copy(),
            "g": self.g.copy(),
            "holding": self.holding,
            "t": self.t,
        }

    def step(self, act: np.ndarray, close: bool) -> None:
        if self.done or self.t >= self.max_steps:
            return
        self.g = np.clip(self.g + np.clip(act, -1, 1) * 0.55, -3.4, 3.4)

        # grasp / release
        if close and not self.holding:
            if np.linalg.norm(self.g - self.o) < CONTACT_R:
                if self.oppose_left > 0 and self.rng.random() < 0.35:
                    # human interference rejects the grasp
                    self.o = self.o + self.rng.normal(0, 0.10, size=2)
                    self.true_events.append((self.t, "GRASP_FAIL", "OPPOSE", 1.0))
                elif self.rng.random() < 0.92:
                    self.holding = True
                    self.raised = 0
                else:
                    self.o = self.o + self.rng.normal(0, 0.05, size=2)
                    self.true_events.append((self.t, "GRASP_FAIL", "ACCIDENT", 1.0))
        elif self.holding:
            self.o = self.g.copy()
            self.raised += 1
            if not close:
                self.holding = False
                if np.linalg.norm(self.g - self.q) < 0.35:
                    self.done = True

        if not self.holding:
            self.raised = 0

        # ---- interference process ----
        self.frame_intent = None
        if self.oppose_left > 0:
            self.frame_intent = "OPPOSE"
            self._oppose_step(act, close)
            self.oppose_left -= 1
        elif self.p_event > 0 and self.t > 2 and self.rng.random() < self.p_event:
            if self.only_intent is not None:
                w = self.only_intent
            else:
                w = self.rng.choice(INTENTS, p=[0.35, 0.20, 0.25, 0.20])
            if w is not None:
                self.frame_intent = w
                self._inject(w)

        # ---- phase credit + dynamics ----
        if np.linalg.norm(self.g - (self.g if self.holding else self.o)) < CONTACT_R:
            self._credit("approach")
        if self.holding:
            self._credit("grasp")
            if self.raised >= LIFT_STEPS:
                self._credit("lift")
            if np.linalg.norm(self.g - self.q) < 0.40:
                self._credit("transport")
        if self.done:
            self._credit("place")
        self.t += 1

    def _inject(self, w: str) -> None:
        if w == "ACCIDENT":
            if self.holding:
                self.holding = False
                self.o = self.g + self.rng.normal(0, 0.50, size=2)
            else:
                self.o = self.o + self.rng.normal(0, 0.85, size=2)
            self.true_events.append((self.t, "OBJ_JUMP", w, float(np.linalg.norm(self.g - self.o))))
        elif w == "ASSIST":
            if self.holding:
                d = self.q - self.g
                n = float(np.linalg.norm(d))
                step = 0.0
                if n > 0.4:
                    step = min(n - 0.35, self.rng.uniform(0.6, 1.0))
                    self.g = self.g + d / n * step
                    self.o = self.g.copy()
            else:
                d = self.q - self.o
                n = float(np.linalg.norm(d))
                step = 0.0
                if n > 0.4:
                    step = min(n - 0.35, self.rng.uniform(0.7, 1.2))
                    self.o = self.o + d / n * step
            self.true_events.append((self.t, "OBJ_JUMP", w, float(step)))
        elif w == "OPPOSE":
            self.oppose_left = int(self.rng.integers(4, 8))
            d = self.o - self.q
            n = float(np.linalg.norm(d))
            self.oppose_dir = d / n if n > 1e-6 else np.array([1.0, 0.0])
            self.true_events.append((self.t, "OPPOSE_START", w, float(self.oppose_left)))
            self._oppose_step(np.zeros(2), False)
        elif w == "GOAL_RELOC":
            old = self.q.copy()
            for _ in range(20):
                cand = self.rng.uniform(1.4, 2.9, size=2)
                if np.linalg.norm(cand - old) > 0.9:
                    self.q = cand
                    break
            self.true_events.append((self.t, "GOAL_JUMP", w, float(np.linalg.norm(self.q - old))))

    def _oppose_step(self, act: np.ndarray, close: bool) -> None:
        # human pushes object away from goal; active chasing costs extra displacement
        if self.holding:
            if self.rng.random() < (0.50 if np.linalg.norm(act) > 0.1 else 0.15):
                self.holding = False
                self.o = self.g + self.oppose_dir * self.rng.uniform(0.4, 0.7)
                self.true_events.append((self.t, "KNOCK", "OPPOSE", 1.0))
            else:
                self.g = self.g + self.oppose_dir * 0.25
                self.o = self.g.copy()
        else:
            active = np.linalg.norm(act) > 0.1 or close
            mag = 0.30 + (0.30 if active else 0.0)
            self.o = self.o + self.oppose_dir * mag + self.rng.normal(0, 0.05, size=2)


# ===================== 2. Intent classifier (softmax LR) =====================
def intent_features(align: float, rep: int, goal_jump: float, mag: float, holding: bool) -> np.ndarray:
    return np.array([
        1.0,
        float(np.clip(align, -1.0, 1.0)),
        min(rep, 6) / 6.0,
        min(goal_jump, 2.0) / 2.0,
        min(mag, 2.0) / 2.0,
        1.0 if holding else 0.0,
    ])


class IntentHead:
    def __init__(self) -> None:
        self.W = np.zeros((len(INTENTS), 6))

    def probs(self, f: np.ndarray) -> np.ndarray:
        z = self.W @ f
        z -= z.max()
        e = np.exp(z)
        return e / e.sum()

    @staticmethod
    def synth_dataset(seed: int = 0, n: int = 5000) -> Tuple[np.ndarray, List[int]]:
        rng = np.random.default_rng(seed)
        X, y = [], []
        for k, w in enumerate(INTENTS):
            for _ in range(n):
                if w == "ACCIDENT":
                    align = float(np.clip(rng.normal(0.0, 0.45), -1, 1))
                    rep = 1
                    gj = 0.0
                    mag = float(abs(rng.normal(0.75, 0.25)))
                    hold = bool(rng.random() < 0.4)
                elif w == "ASSIST":
                    align = float(np.clip(rng.normal(0.78, 0.25), -1, 1))
                    rep = 1
                    gj = 0.0
                    mag = float(rng.uniform(0.35, 1.1))
                    hold = bool(rng.random() < 0.4)
                elif w == "OPPOSE":
                    align = float(np.clip(rng.normal(-0.72, 0.30), -1, 1))
                    rep = int(rng.integers(1, 7))
                    gj = 0.0
                    mag = float(rng.uniform(0.2, 0.8))
                    hold = bool(rng.random() < 0.4)
                else:  # GOAL_RELOC
                    align = float(np.clip(rng.normal(0.0, 0.30), -1, 1))
                    rep = 1
                    gj = float(abs(rng.normal(0.95, 0.35)))
                    mag = float(abs(rng.normal(0.10, 0.05)))
                    hold = bool(rng.random() < 0.3)
                X.append(intent_features(align, rep, gj, mag, hold))
                y.append(k)
        return np.array(X), y

    def fit(self, X: np.ndarray, y: List[int], iters: int = 1200, lr: float = 0.5) -> None:
        Y = np.zeros((len(y), len(INTENTS)))
        for i, k in enumerate(y):
            Y[i, k] = 1.0
        for _ in range(iters):
            Z = X @ self.W.T
            Z -= Z.max(axis=1, keepdims=True)
            P = np.exp(Z); P /= P.sum(axis=1, keepdims=True)
            grad = (P - Y).T @ X / len(y)
            self.W -= lr * grad


# ===================== 3. Policy: baseline vs IRDA =====================
@dataclass
class Config:
    mode: str = "B1_PARD"      # B0_blind / B1_PARD / B2_IRDA / B3_oracle
    seed: int = 0


class LiveIntent:
    """Feature extraction from consecutive observations + EMA posterior."""
    def __init__(self, head: IntentHead) -> None:
        self.head = head
        self.b = np.ones(len(INTENTS)) / len(INTENTS)
        self.rep = 0
        self.last_disturb = -99

    def reset(self) -> None:
        self.b = np.ones(len(INTENTS)) / len(INTENTS)
        self.rep = 0
        self.last_disturb = -99

    def update(self, t: int, do: float, align: float, goal_jump: float,
               holding: bool) -> Optional[Dict[str, object]]:
        if do > 0.12 or goal_jump > 0.12:
            self.rep = self.rep + 1 if (t - self.last_disturb) <= 1 else 1
            self.last_disturb = t
            f = intent_features(align, self.rep, goal_jump, do, holding)
            p = self.head.probs(f)
            self.b = 0.45 * self.b + 0.55 * p
            return {"align": align, "goal_jump": goal_jump, "mag": do, "rep": self.rep}
        if t - self.last_disturb > 2:
            self.rep = 0
            self.b = 0.8 * self.b + 0.2 * (np.ones(len(INTENTS)) / len(INTENTS))
        return None


def run_episode(env: Env, cfg: Config, head: IntentHead) -> Dict[str, object]:
    env.reset()
    obs = env.observe()
    q_hat = obs["q"].copy()
    phase = "approach"
    lift_left = -1
    pause = 0
    blind_left = 5
    yield_left = 0
    last_o = obs["o"].copy()
    last_q = obs["q"].copy()
    last_g = obs["g"].copy()
    last_act = np.zeros(2)
    last_hold = bool(obs["holding"])
    live = LiveIntent(head); live.reset()
    conv = []          # (true_intent, pred_intent)
    pending_true: Optional[str] = None

    while env.t < env.max_steps and not env.done:
        o, q, g = obs["o"], obs["q"], obs["g"]
        holding = bool(obs["holding"])
        dq = float(np.linalg.norm(q - last_q))
        dropped = last_hold and not holding
        if last_hold and holding:
            # external push while holding: residual between observed and commanded gripper motion
            dvec = g - (last_g + np.clip(last_act, -1, 1) * 0.55)
            do = float(np.linalg.norm(dvec))
            to_goal = q - last_g
        else:
            dvec = o - last_o
            do = float(np.linalg.norm(dvec))
            to_goal = q - last_o
        if dropped:
            do = max(do, 0.5)
        if do > 0.12 or dq > 0.12:
            nn = float(np.linalg.norm(dvec) * np.linalg.norm(to_goal))
            align = float(dvec @ to_goal / nn) if nn > 1e-6 else 0.0
            ev = live.update(env.t, do, align, dq, last_hold)
        else:
            align = 0.0
            ev = live.update(env.t, 0.0, 0.0, 0.0, holding)

        # latent intent of the previous env step (audit / oracle only; B1/B2 do not use it)
        true_w = env.frame_intent
        if true_w is not None and ev is not None and cfg.mode in ("B2_IRDA", "B3_oracle"):
            conv.append((true_w, INTENTS[int(np.argmax(live.b))]))

        # ---------------- control ----------------
        act = np.zeros(2)
        close = False
        speed_scale = 1.0

        if cfg.mode == "B0_blind":
            if phase == "approach":
                d = float(np.linalg.norm(g - o))
                if d > CONTACT_R:
                    act = (o - g) / max(d, 1e-6)
                else:
                    close = True
                    phase = "grasp_wait"; blind_left = 5
            elif phase in ("grasp_wait", "blind_close"):
                close = True
                blind_left -= 1
                if blind_left <= 0:
                    phase = "lift"; lift_left = LIFT_STEPS
            elif phase == "lift":
                close = True; lift_left -= 1
                if lift_left <= 0:
                    phase = "transport"
            elif phase == "transport":
                close = True
                d = float(np.linalg.norm(g - q))
                if d < 0.35:
                    phase = "place"
                else:
                    act = (q - g) / max(d, 1e-6)
            else:
                close = False
                if not holding:
                    phase = "approach"
        else:
            # B1: unconditional rollback on any object event; ignores goal relocation
            # B2: intent-conditioned arbitration; B3: oracle intent arbitration
            if cfg.mode == "B1_PARD":
                q_hat = q.copy()   # PARD v1.1 tracks the observable goal position
                intent = "ACCIDENT" if ((ev is not None and (do > 0.12 or dropped or dq > 0.12)) or pause > 0) else None
                if (ev is not None and (do > 0.12 or dropped or dq > 0.12)):
                    pause = 2
                    phase = "approach"; lift_left = -1
            else:
                b = live.b
                if cfg.mode == "B3_oracle" and true_w is not None:
                    intent = true_w
                else:
                    intent = INTENTS[int(np.argmax(b))]
                    conf = float(np.max(b))
                    if conf < 0.45:
                        intent = "ACCIDENT"
                if intent == "GOAL_RELOC":
                    # persistent target relocation: update q_hat after observing new q
                    if np.linalg.norm(q - q_hat) > 0.35:
                        q_hat = q.copy()
                    if phase == "transport":
                        pass
                elif intent == "ASSIST":
                    # accept human help: keep current progress, just re-anchor object
                    if phase == "approach":
                        pass
                elif intent == "OPPOSE":
                    yield_left = 2
                    if not holding:
                        phase = "approach"; lift_left = -1
                else:  # ACCIDENT
                    if ev is not None and (do > 0.12 or dropped):
                        pause = 1
                        phase = "approach"; lift_left = -1

            if pause > 0:
                pause -= 1
                close = holding
                env.step(act, close)
                last_o, last_q, last_hold = o.copy(), q.copy(), holding
                last_g = g.copy(); last_act = np.zeros(2)
                obs = env.observe()
                continue

            if yield_left > 0 and intent == "OPPOSE":
                yield_left -= 1
                env.step(np.zeros(2), holding)
                last_o, last_q, last_hold = o.copy(), q.copy(), holding
                last_g = g.copy(); last_act = np.zeros(2)
                obs = env.observe()
                continue

            if phase == "approach":
                d = float(np.linalg.norm(g - o))
                if d > CONTACT_R:
                    act = (o - g) / max(d, 1e-6)
                else:
                    close = True
                    phase = "grasp_wait"
                    blind_left = 4
            elif phase == "grasp_wait":
                close = True
                if holding:
                    phase = "lift"; lift_left = LIFT_STEPS
                else:
                    blind_left -= 1
                    if blind_left <= 0:
                        # failed grasp -> re-approach current object
                        phase = "approach"
            elif phase == "lift":
                close = True; lift_left -= 1
                if not holding:
                    phase = "approach"
                elif lift_left <= 0:
                    phase = "transport"
            elif phase == "transport":
                close = True
                if not holding:
                    phase = "approach"
                else:
                    d = float(np.linalg.norm(g - q_hat))
                    if d < 0.35:
                        phase = "place"
                    else:
                        act = (q_hat - g) / max(d, 1e-6)
            else:  # place
                close = False
                if not holding:
                    if np.linalg.norm(g - q) < 0.35:
                        phase = "done"
                    else:
                        phase = "approach"

        env.step(act, close)
        last_o, last_q, last_hold = o.copy(), q.copy(), holding
        last_g = g.copy(); last_act = act.copy()
        obs = env.observe()

    return {
        "success": bool(env.done),
        "score": float(env.score),
        "steps": int(env.t),
        "conv": conv,
    }


# ===================== 4. Evaluation =====================
def eval_cfg(mode: str, p_event: float, head: IntentHead, n_eps: int = 300) -> Dict[str, float]:
    rs = []
    for ep in range(n_eps):
        env = Env(rng=np.random.default_rng(20_000 + 101 * ep), p_event=p_event)
        rs.append(run_episode(env, Config(mode=mode), head))
    return {
        "sr": float(np.mean([r["success"] for r in rs])),
        "score": float(np.mean([r["score"] for r in rs])),
        "steps": float(np.mean([r["steps"] for r in rs])),
    }


def intent_metrics(mode: str, p_event: float, head: IntentHead, n_eps: int = 200) -> Dict[str, object]:
    cm = np.zeros((len(INTENTS), len(INTENTS)), dtype=int)
    for ep in range(n_eps):
        env = Env(rng=np.random.default_rng(30_000 + 103 * ep), p_event=p_event)
        r = run_episode(env, Config(mode=mode), head)
        for t, pr in r["conv"]:
            cm[INTENTS.index(t), INTENTS.index(pr)] += 1
    acc = float(np.trace(cm) / max(1, cm.sum()))
    return {"cm": cm, "acc": acc}


def eval_only_intent(mode: str, only: str, p_event: float, head: IntentHead,
                     n_eps: int = 200, max_steps: int = 50) -> Dict[str, float]:
    rs = []
    for ep in range(n_eps):
        env = Env(rng=np.random.default_rng(40_000 + 107 * ep),
                  p_event=p_event, only_intent=only, max_steps=max_steps)
        rs.append(run_episode(env, Config(mode=mode), head))
    return {
        "sr": float(np.mean([r["success"] for r in rs])),
        "score": float(np.mean([r["score"] for r in rs])),
        "steps": float(np.mean([r["steps"] for r in rs])),
    }


def main() -> None:
    print("=" * 104)
    print("IRDA v1.2 synthetic self-check (2-D tabletop pick-place; pure observations)")
    head = IntentHead()
    X, y = IntentHead.synth_dataset(seed=7, n=6000)
    head.fit(X, y)
    print("\n[0] Intent head trained on synthetic labeled event windows")
    for k, w in enumerate(INTENTS):
        print(f"    {w:<11s} W = {np.round(head.W[k], 2)}")

    print("\n[1] Mixed interference (max_steps=85, 200 eps): success% / mean step-score / mean steps")
    print("    " + f"{'config':<22s}" + "".join(f"| p={p:<4.2f}{'':<17s}" for p in (0.0, 0.06, 0.10, 0.15)))
    names = [("B0_blind", "B0 blind phases"), ("B1_PARD", "B1 PARD v1.1"),
             ("B2_IRDA", "B2 IRDA (inferred)"), ("B3_oracle", "B3 IRDA (oracle intent)")]
    for mode, label in names:
        cells = []
        for p in (0.0, 0.06, 0.10, 0.15):
            m = eval_cfg(mode, p, head, n_eps=200)
            cells.append(f"{m['sr']:4.0%}/{m['score']:5.1f}/{m['steps']:5.1f}")
        print(f"    {label:<22s}" + "".join(f"| {c:<21s}" for c in cells))

    p_cm = 0.10
    print(f"\n[2] Intent confusion matrix (B2, p={p_cm:.2f}, 200 eps; rows=true, cols=pred)")
    im = intent_metrics("B2_IRDA", p_cm, head, n_eps=200)
    cm = im["cm"]
    print("    " + " " * 12 + "".join(f"{w:>12s}" for w in INTENTS))
    for i, w in enumerate(INTENTS):
        print(f"    {w:<12s}" + "".join(f"{cm[i, j]:>12d}" for j in range(len(INTENTS))))
    print(f"    event-window accuracy = {im['acc']:.3f}")

    print("\n[3] Per-intent stress (only one disturbance intent active; p=0.10, max_steps=50, 200 eps)")
    print("    " + f"{'intent':<12s}" + f"{'B0 sr/score/steps':>22s}" + f"{'B1 sr/score/steps':>22s}" + f"{'B2 sr/score/steps':>22s}")
    for only in INTENTS:
        vals = []
        for mode in ("B0_blind", "B1_PARD", "B2_IRDA"):
            r = eval_only_intent(mode, only, 0.10, head)
            vals.append(f"{r['sr']:4.0%}/{r['score']:5.1f}/{r['steps']:4.1f}")
        print(f"    {only:<12s}" + "".join(f"{v:>22s}" for v in vals))
    print("=" * 104)

if __name__ == "__main__":
    main()
