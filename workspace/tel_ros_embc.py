from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import math
import numpy as np


@dataclass
class StampedCommand:
    seq: int
    src_ts: float
    recv_ts: float
    holder: str
    epoch: int
    v: float
    deadman: bool = True
    steer: float = 0.0


@dataclass
class Lease:
    epoch: int
    holder: str
    t_start: float
    t_expire: float
    chunk_id: int
    revoked: bool = False


class LeaseManager:
    def __init__(self) -> None:
        self.epoch = 0
        self.current: Optional[Lease] = None

    def issue(self, holder: str, now: float, ttl: float, chunk_id: int = 0) -> Lease:
        self.epoch += 1
        if self.current is not None:
            self.current.revoked = True
        self.current = Lease(self.epoch, holder, now, now + ttl, chunk_id)
        return self.current

    def renew(self, holder: str, epoch: int, now: float, ttl: float) -> bool:
        c = self.current
        if c is None or c.revoked:
            return False
        if c.holder != holder or c.epoch != epoch:
            return False
        if now > c.t_expire:
            return False
        c.t_expire = now + ttl
        return True

    def valid(self, epoch: int, holder: str, now: float) -> bool:
        c = self.current
        return (
            c is not None
            and not c.revoked
            and c.epoch == epoch
            and c.holder == holder
            and now <= c.t_expire
        )

    def revoke(self) -> int:
        if self.current is not None:
            self.current.revoked = True
        self.epoch += 1
        return self.epoch


class SafetyFilter:
    def __init__(
        self,
        v_max: float = 1.0,
        d_min: float = 0.25,
        k: float = 1.8,
        max_decel: float = 2.5,
    ) -> None:
        self.v_max = v_max
        self.d_min = d_min
        self.k = k
        self.max_decel = max_decel

    def safe_bound(self, dist: float, v_cmd: float, L_pred: float = 0.0) -> float:
        v_eff = max(0.0, min(v_cmd, self.v_max))
        d_eff = dist - v_eff * max(0.0, L_pred)
        if d_eff <= self.d_min:
            return 0.0
        bound = self.k * (d_eff - self.d_min)
        brake_bound = math.sqrt(max(0.0, 2.0 * self.max_decel * max(0.0, d_eff - self.d_min)))
        return min(self.v_max, bound, brake_bound)

    def apply(
        self, v_cmd: float, dist: Optional[float], L_pred: float = 0.0
    ) -> Tuple[float, bool]:
        v = max(-self.v_max, min(self.v_max, v_cmd))
        if dist is None:
            return v, False
        if v > 0.0:
            ub = self.safe_bound(dist, v, L_pred)
            if v > ub:
                return ub, True
        return v, False


class CommandMux:
    def __init__(
        self,
        lease_mgr: LeaseManager,
        safety_filter: SafetyFilter,
        cmd_deadline: float = 0.10,
        age_limit: float = 0.50,
    ) -> None:
        self.lease_mgr = lease_mgr
        self.filter = safety_filter
        self.cmd_deadline = cmd_deadline
        self.age_limit = age_limit
        self.last_seq: Dict[str, int] = {}
        self.reject_counts: Dict[str, int] = {}

    def _reject(self, reason: str) -> Tuple[bool, float, str]:
        self.reject_counts[reason] = self.reject_counts.get(reason, 0) + 1
        return False, 0.0, reason

    def submit(
        self,
        cmd: StampedCommand,
        now: float,
        dist: Optional[float] = None,
        L_pred: float = 0.0,
    ) -> Tuple[bool, float, str]:
        if not self.lease_mgr.valid(cmd.epoch, cmd.holder, now):
            return self._reject("BAD_LEASE")
        if not cmd.deadman:
            return self._reject("DEADMAN")
        if now - cmd.recv_ts > self.cmd_deadline:
            return self._reject("STALE_RECV")
        if now - cmd.src_ts > self.age_limit:
            return self._reject("STALE_SRC")
        if cmd.seq <= self.last_seq.get(cmd.holder, -1):
            return self._reject("REORDER")
        self.last_seq[cmd.holder] = cmd.seq
        v, clipped = self.filter.apply(cmd.v, dist, L_pred)
        return True, v, "CLIPPED" if clipped else "OK"


class NaiveRaceMux:
    def __init__(self, safety_filter: SafetyFilter, cmd_deadline: float = 0.10) -> None:
        self.filter = safety_filter
        self.cmd_deadline = cmd_deadline
        self.last_v = 0.0
        self.reject_counts: Dict[str, int] = {}

    def submit(
        self,
        cmd: StampedCommand,
        now: float,
        dist: Optional[float] = None,
        L_pred: float = 0.0,
    ) -> Tuple[bool, float, str]:
        if now - cmd.recv_ts > self.cmd_deadline:
            self.reject_counts["STALE_RECV"] = self.reject_counts.get("STALE_RECV", 0) + 1
            return False, self.last_v, "STALE_RECV"
        if not cmd.deadman:
            self.reject_counts["DEADMAN"] = self.reject_counts.get("DEADMAN", 0) + 1
            return False, self.last_v, "DEADMAN"
        v, clipped = self.filter.apply(cmd.v, dist, L_pred)
        self.last_v = v
        return True, v, "CLIPPED" if clipped else "OK"


class TeleopPredictor:
    def __init__(self, model_gain: float = 1.0, max_horizon: float = 0.8) -> None:
        self.model_gain = model_gain
        self.max_horizon = max_horizon
        self.last_cmd: Optional[StampedCommand] = None

    def observe(self, cmd: StampedCommand) -> None:
        self.last_cmd = cmd

    def predict_velocity(self, now: float) -> Tuple[float, float]:
        if self.last_cmd is None:
            return 0.0, float("inf")
        age = max(0.0, now - self.last_cmd.src_ts)
        if age > self.max_horizon:
            return 0.0, age
        return self.model_gain * self.last_cmd.v, age


@dataclass
class Material:
    name: str
    energy: float
    risk: float
    fto: bool
    switch_cost: float = 0.0
    applies_to: Tuple[str, ...] = ("any",)


def select_material(
    materials: List[Material],
    state: Dict[str, float],
    margin_req: float,
    L: float,
    deadline_remaining: float,
    prev_name: Optional[str] = None,
    requested: Optional[str] = None,
) -> Tuple[Optional[Material], str]:
    pool = [m for m in materials if m.fto and m.name in state.get("allowed", [m.name])]
    if requested is not None:
        wanted = [m for m in materials if m.name == requested]
        if not wanted or not wanted[0].fto:
            return _pick_material(pool, state, margin_req, L, deadline_remaining, prev_name), "FTO_REJECTED"
        m = wanted[0]
        margin = state.get("margin", 0.9) - 0.15 * m.risk - 0.25 * L
        sc = m.switch_cost if (prev_name is not None and prev_name != m.name) else 0.0
        if m in pool and margin >= margin_req and (sc + 0.10) * (1.0 + L) <= deadline_remaining:
            return m, "REQUESTED"
    feasible = []
    for m in pool:
        margin = state.get("margin", 0.9) - 0.15 * m.risk - 0.25 * L
        if margin < margin_req:
            continue
        sc = 0.0
        if prev_name is not None and prev_name != m.name:
            sc = m.switch_cost + 0.15
        if (sc + 0.10) * (1.0 + L) > deadline_remaining:
            continue
        cost = m.energy + 1.5 * m.risk + 0.5 * sc + 0.2 * L * (1.0 if prev_name != m.name else 0.0)
        if requested is not None and m.name == requested:
            cost *= 0.8
        feasible.append((cost, m))
    if not feasible:
        return None, "NO_FEASIBLE"
    feasible.sort(key=lambda x: x[0])
    return feasible[0][1], "REQUESTED" if requested and feasible[0][1].name == requested else "AUTO"


def _pick_material(pool, state, margin_req, L, deadline_remaining, prev_name):
    best = None
    best_cost = float("inf")
    for m in pool:
        margin = state.get("margin", 0.9) - 0.15 * m.risk - 0.25 * L
        if margin < margin_req:
            continue
        sc = m.switch_cost if (prev_name is not None and prev_name != m.name) else 0.0
        if (sc + 0.10) * (1.0 + L) > deadline_remaining:
            continue
        cost = m.energy + 1.5 * m.risk + 0.5 * sc
        if cost < best_cost:
            best_cost = cost
            best = m
    return best


class LinearPolicy:
    def __init__(self) -> None:
        self.w = np.zeros(3)

    @staticmethod
    def features(alert: float) -> np.ndarray:
        return np.array([1.0, alert, alert * alert])

    def predict(self, alert: float) -> float:
        return float(self.features(alert) @ self.w)

    def fit(self, X: np.ndarray, y: np.ndarray, sample_weight: Optional[np.ndarray] = None) -> None:
        if sample_weight is None:
            sample_weight = np.ones(len(y))
        sw = np.asarray(sample_weight, dtype=float)
        Xw = X * np.sqrt(sw)[:, None]
        yw = y * np.sqrt(sw)
        A = Xw.T @ Xw + 1e-6 * np.eye(X.shape[1])
        self.w = np.linalg.solve(A, Xw.T @ yw)


def intervention_learning_demo(seed: int = 7) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    n_normal, n_int = 180, 24
    a_norm = rng.uniform(0.0, 0.35, n_normal)
    y_norm = 0.85 - 0.65 * a_norm * a_norm + rng.normal(0, 0.012, n_normal)
    a_int = rng.uniform(0.55, 1.0, n_int)
    y_int = 0.85 - 0.65 * a_int * a_int + rng.normal(0, 0.025, n_int)
    a_all = np.concatenate([a_norm, a_int])
    y_all = np.concatenate([y_norm, y_int])
    X_all = np.vstack([np.array([1.0, a, a * a]) for a in a_all])

    prior = LinearPolicy()
    prior.fit(np.vstack([np.array([1.0, a, a * a]) for a in a_norm]), y_norm)

    unweighted = LinearPolicy()
    unweighted.fit(X_all, y_all)

    w = np.concatenate([np.ones(n_normal), np.full(n_int, 8.0)])
    weighted = LinearPolicy()
    weighted.fit(X_all, y_all, sample_weight=w)

    grid = np.linspace(0.55, 1.0, 40)
    y_true = 0.85 - 0.65 * grid * grid

    def rmse(policy: LinearPolicy) -> float:
        pred = np.array([policy.predict(a) for a in grid])
        return float(np.sqrt(np.mean((pred - y_true) ** 2)))

    return {
        "prior_rmse": rmse(prior),
        "unweighted_rmse": rmse(unweighted),
        "weighted_rmse": rmse(weighted),
        "prior_zone_speed": prior.predict(1.0),
        "weighted_zone_speed": weighted.predict(1.0),
    }


@dataclass
class EpisodeSpec:
    z_start: float
    z_end: float
    L_human: float
    L_req: float
    L_cmd: float
    L_obs: float = 0.05


def _episode_specs(n: int, seed: int, high_delay: bool = False) -> List[EpisodeSpec]:
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        zs = float(rng.uniform(1.2, 2.8))
        out.append(
            EpisodeSpec(
                z_start=zs,
                z_end=zs + 0.8,
                L_human=float(rng.uniform(0.12, 0.20)),
                L_req=0.02,
                L_cmd=float(rng.uniform(0.45, 0.65) if high_delay else rng.uniform(0.05, 0.10)),
                L_obs=0.05,
            )
        )
    return out


def run_episode(mode: str, spec: EpisodeSpec) -> Dict[str, float]:
    dt = 0.02
    max_time = 12.0
    goal = 5.0
    nominal_v = 0.85
    slow_v = 0.18
    safe_zone_v = 0.30
    detect_range = 1.0
    zs, ze = spec.z_start, spec.z_end

    x = 0.0
    v = 0.0
    t = 0.0
    violation = 0.0
    blocked = False
    stale_rejects = 0
    handover_time = None
    triggered = False
    t_trigger = None
    teleop_active = False
    teleop_ready_t = None
    t_teleop_first = None
    return_requested = False
    return_done = False
    t_return_start = None
    in_zone_high = 0.0
    t_stop = None
    stalled_after_trigger = 0.0
    auto_seq = 0
    tele_seq = 0
    pending_arrivals: List[Tuple[float, StampedCommand]] = []
    lease_mgr = LeaseManager()
    sf = SafetyFilter(v_max=1.0, d_min=0.25, k=1.8, max_decel=2.5)
    mux: CommandMux | NaiveRaceMux
    if mode == "naive_race":
        mux = NaiveRaceMux(sf)
    else:
        mux = CommandMux(lease_mgr, sf, cmd_deadline=0.10, age_limit=0.60)
    lease = lease_mgr.issue("autonomy", 0.0, ttl=0.5, chunk_id=0)
    autonomy_epoch = lease.epoch
    teleop_epoch = -1
    pulse_t = 0.0
    tele_pulse_t = 0.0
    applied_v = 0.0

    L_total = spec.L_req + spec.L_human + spec.L_cmd + spec.L_obs
    lead_need = nominal_v * (L_total + 0.25) + 0.25
    trigger_dist = min(detect_range, lead_need)

    while t < max_time and x < goal:
        uncertainty = (x >= zs - detect_range) and (x <= ze + 0.5) and not return_done

        if mode == "autonomy_only":
            v_des = nominal_v
        elif mode == "safe_stop":
            if uncertainty:
                if t_stop is None:
                    t_stop = t
                v_des = 0.0
                if t - t_stop > 6.0:
                    blocked = True
                    break
            else:
                v_des = nominal_v
        elif mode == "naive_race":
            if not triggered and uncertainty and (zs - x) <= trigger_dist:
                triggered = True
                t_trigger = t
                teleop_ready_t = t + spec.L_req + spec.L_human
            if triggered:
                if t >= teleop_ready_t:
                    teleop_active = True
                if teleop_active:
                    v_des = slow_v if (zs - 0.4 <= x <= ze + 0.35) else nominal_v
                    if x > ze + 0.45:
                        return_done = True
                else:
                    v_des = 0.0
            else:
                v_des = nominal_v
        else:
            if not triggered and uncertainty and (zs - x) <= trigger_dist:
                triggered = True
                t_trigger = t
                lease_mgr.revoke()
                teleop_epoch = lease_mgr.issue("teleop", t, ttl=0.15, chunk_id=0).epoch
                teleop_ready_t = t + spec.L_req + spec.L_human
                if lead_need > detect_range:
                    stalled_after_trigger = 0.0
            if triggered:
                if teleop_epoch < 0:
                    teleop_epoch = -2
                if not teleop_active and t >= teleop_ready_t:
                    teleop_active = True
                if teleop_active and not return_requested:
                    v_des = slow_v if (zs - 0.4 <= x <= ze + 0.35) else nominal_v
                    if x > ze + 0.45:
                        return_requested = True
                        t_return_start = t
                        lease_mgr.revoke()
                        lease = lease_mgr.issue("autonomy", t, ttl=0.5, chunk_id=1)
                        autonomy_epoch = lease.epoch
                        teleop_epoch = -1
                elif return_requested:
                    if not return_done and t >= (t_return_start or 0.0) + 0.12:
                        return_done = True
                    v_des = nominal_v if return_done else 0.0
                else:
                    v_des = 0.0
            else:
                v_des = nominal_v

        auto_pulse = (t - pulse_t) >= 0.10
        if auto_pulse:
            pulse_t = t
            auto_seq += 1
            src = t
            if mode == "naive_race":
                cmd = StampedCommand(auto_seq, src, src + 0.04, "autonomy", 0, nominal_v, True)
                pending_arrivals.append((src + 0.04, cmd))
            elif triggered and return_requested and return_done:
                cmd = StampedCommand(auto_seq, src, src + 0.04, "autonomy", autonomy_epoch, nominal_v, True)
                pending_arrivals.append((src + 0.04, cmd))
            elif not triggered:
                cmd = StampedCommand(auto_seq, src, src + 0.04, "autonomy", autonomy_epoch, nominal_v, True)
                pending_arrivals.append((src + 0.04, cmd))
            elif mode != "naive_race" and triggered:
                cmd = StampedCommand(auto_seq, src, src + 0.04, "autonomy", autonomy_epoch if return_requested else autonomy_epoch, nominal_v, True)
                pending_arrivals.append((src + 0.04, cmd))

        if teleop_active:
            tele_pulse = (t - tele_pulse_t) >= 0.05
            if tele_pulse:
                tele_pulse_t = t
                tele_seq += 1
                obs_x = x
                if zs - 0.4 <= obs_x <= ze + 0.35:
                    tv = slow_v
                else:
                    tv = nominal_v
                src = t
                if mode == "naive_race":
                    cmd = StampedCommand(tele_seq, src, src + spec.L_cmd, "teleop", 0, tv, True)
                    pending_arrivals.append((src + spec.L_cmd, cmd))
                elif teleop_epoch > 0:
                    cmd = StampedCommand(tele_seq, src, src + spec.L_cmd, "teleop", teleop_epoch, tv, True)
                    pending_arrivals.append((src + spec.L_cmd, cmd))

        due = [p for p in pending_arrivals if p[0] <= t + 1e-9]
        pending_arrivals = [p for p in pending_arrivals if p[0] > t + 1e-9]
        due.sort(key=lambda p: p[0])
        for _, cmd in due:
            ok, new_v, reason = mux.submit(cmd, t, dist=None, L_pred=spec.L_cmd)
            if ok:
                applied_v = new_v
                if cmd.holder == "teleop" and t_teleop_first is None:
                    t_teleop_first = t
                    handover_time = t - (t_trigger or t)
            else:
                if reason == "BAD_LEASE":
                    stale_rejects += 1

        v = applied_v
        x += v * dt
        t += dt
        if zs <= x <= ze and v > safe_zone_v:
            in_zone_high += dt
            if in_zone_high > 0.08:
                violation += 1.0
        else:
            in_zone_high = 0.0

    success = (x >= goal - 1e-6) and violation == 0.0 and not blocked
    return {
        "success": float(success),
        "violation": float(violation > 0),
        "blocked": float(blocked),
        "reached": float(x >= goal - 1e-6),
        "handover_time": float(handover_time if handover_time is not None else -1.0),
        "stale_rejects": float(stale_rejects),
        "final_x": float(x),
        "time": float(t),
    }


def summarize(mode: str, specs: List[EpisodeSpec]) -> Dict[str, float]:
    rows = [run_episode(mode, s) for s in specs]
    n = len(rows)
    hand = [r["handover_time"] for r in rows if r["handover_time"] >= 0]
    return {
        "mode": mode,
        "n": n,
        "success": sum(r["success"] for r in rows) / n,
        "violation": sum(r["violation"] for r in rows) / n,
        "blocked": sum(r["blocked"] for r in rows) / n,
        "handover_ms": (1000.0 * float(np.mean(hand))) if hand else -1.0,
        "stale_rejects": float(np.mean([r["stale_rejects"] for r in rows])),
        "mean_time": float(np.mean([r["time"] for r in rows])),
    }


def demo() -> None:
    print("=" * 78)
    print("[Demo 1] Fencing lease: stale autonomy command rejected after handover")
    lm = LeaseManager()
    sf = SafetyFilter()
    mux = CommandMux(lm, sf, cmd_deadline=0.10, age_limit=0.60)
    lease_auto = lm.issue("autonomy", 0.0, ttl=0.30, chunk_id=0)
    now = 0.10
    c_auto = StampedCommand(1, 0.05, 0.10, "autonomy", lease_auto.epoch, 0.8)
    print("  autonomy valid   :", mux.submit(c_auto, now, dist=None))
    lm.revoke()
    lease_tel = lm.issue("teleop", 0.20, ttl=0.20, chunk_id=0)
    now = 0.25
    c_stale = StampedCommand(2, 0.16, 0.24, "autonomy", lease_auto.epoch, 0.8)
    c_tel = StampedCommand(1, 0.18, 0.24, "teleop", lease_tel.epoch, 0.2)
    print("  stale auto epoch :", mux.submit(c_stale, now, dist=None))
    print("  teleop valid     :", mux.submit(c_tel, now, dist=None))
    lm.renew("teleop", lease_tel.epoch, 0.30, ttl=0.20)
    c_tel2 = StampedCommand(2, 0.29, 0.30, "teleop", lease_tel.epoch, 0.2)
    print("  teleop renewed   :", mux.submit(c_tel2, 0.31, dist=None))
    now = 0.70
    c_expired = StampedCommand(3, 0.60, 0.61, "teleop", lease_tel.epoch, 0.2)
    print("  expired lease    :", mux.submit(c_expired, now, dist=None))
    print("  reject_counts    :", mux.reject_counts)
    print()

    print("=" * 78)
    print("[Demo 2] Deadline-aware handover feasibility and safe downgrade")
    for latent in (0.10, 0.35, 0.80):
        remaining = 0.45
        brake = 0.12
        feasible = (latent + brake) <= remaining
        action = "REQUEST_TELEOP" if feasible else "SAFE_STOP_THEN_TELEOP"
        print(f"  L_handover={latent:.2f}s brake={brake:.2f}s D_rem={remaining:.2f}s -> {action}")
    print()

    print("=" * 78)
    print("[Demo 3] Delay-aware safety filter near obstacle")
    sf = SafetyFilter(v_max=1.0, d_min=0.25, k=1.8, max_decel=2.5)
    for L in (0.0, 0.10, 0.40):
        applied, clipped = sf.apply(0.9, dist=0.80, L_pred=L)
        print(f"  dist=0.80 L_pred={L:.2f} v_cmd=0.90 -> v_applied={applied:.3f} clipped={clipped}")
    applied, clipped = sf.apply(1.0, dist=0.40, L_pred=0.05)
    print(f"  unsafe human 1.00 at dist=0.40 -> v_applied={applied:.3f} clipped={clipped}")
    print()

    print("=" * 78)
    print("[Demo 4] FTO-constrained material override under latency and deadline")
    mats = [
        Material("soft_gripper", 0.4, 0.2, True, 0.8, ("grasp", "place")),
        Material("magnetic_gripper", 0.3, 0.3, False, 0.5, ("grasp", "place")),
        Material("low_impedance", 0.3, 0.2, True, 0.0, ("grasp", "place")),
    ]
    state = {"margin": 0.92, "allowed": ["soft_gripper", "magnetic_gripper", "low_impedance"]}
    m1, r1 = select_material(mats, state, margin_req=0.35, L=0.10, deadline_remaining=0.8, requested="magnetic_gripper")
    print(f"  operator requests magnetic_gripper -> {m1.name if m1 else None} reason={r1}")
    m2, r2 = select_material(mats, state, margin_req=0.35, L=0.10, deadline_remaining=0.8, requested="soft_gripper", prev_name="low_impedance")
    print(f"  operator requests soft_gripper     -> {m2.name if m2 else None} reason={r2}")
    m3, r3 = select_material(mats, state, margin_req=0.35, L=0.80, deadline_remaining=0.25, requested="soft_gripper")
    print(f"  high latency tight deadline        -> {m3.name if m3 else None} reason={r3}")
    print()

    print("=" * 78)
    print("[Demo 5] Intervention-weighted chunk learning on novel fragile states")
    res = intervention_learning_demo()
    for k, v in res.items():
        print(f"  {k}={v:.4f}")
    print()

    print("=" * 78)
    print("[Demo 6] Episode comparison (60 episodes per mode)")
    specs = _episode_specs(60, seed=11, high_delay=False)
    for mode in ("autonomy_only", "safe_stop", "naive_race", "tel_fenced"):
        s = summarize(mode, specs)
        print(
            f"  {mode:<13s} success={s['success']:.2f} viol={s['violation']:.2f} "
            f"blocked={s['blocked']:.2f} hand_ms={s['handover_ms']:.1f} "
            f"stale_rej={s['stale_rejects']:.1f} time={s['mean_time']:.2f}"
        )
    print()
    print("=" * 78)
    print("[Demo 7] High-latency stress (30 episodes, L_cmd=0.45-0.65s)")
    specs_hi = _episode_specs(30, seed=23, high_delay=True)
    for mode in ("autonomy_only", "safe_stop", "naive_race", "tel_fenced"):
        s = summarize(mode, specs_hi)
        print(
            f"  {mode:<13s} success={s['success']:.2f} viol={s['violation']:.2f} "
            f"blocked={s['blocked']:.2f} hand_ms={s['handover_ms']:.1f} "
            f"stale_rej={s['stale_rejects']:.1f} time={s['mean_time']:.2f}"
        )
    print("=" * 78)


if __name__ == "__main__":
    demo()
