"""COMMONS small-gain / seam-soundness synthetic mechanism check.

Inspiration words this cycle: robot operating system / open-source ecosystem.

Question.  An open ROS-style commons composes independently certified packages
into a graph.  Each package can pass its own local (node/edge) certificate, yet
the *composition* can still be unsound because the dangerous unit of an
ecosystem is the seam (edge / feedback loop), not the node.  We test three
mechanism claims on small *declared* linear models (no benchmark data):

  A1  Node/edge safety does not imply composition safety.  A graph where every
      edge gain is < 1 can have spectral radius > 1 (fan-in / branching), so an
      impulse response grows even though each dependency "looks" contractive.
  A2  The semantic-versioning / refinement paradox.  A backward-compatible
      upgrade (old static envelopes preserved or shrunk, one new optional edge
      added) can move the graph's spectral radius from < 1 to > 1.  The static
      (semver / assume-guarantee inclusion) check accepts it; only a *gain*
      check (small-gain: rho(Gamma) < 1) rejects it.  The same happens with a
      pure dynamic refinement: identical DC/static gain, but lower damping
      raises the H-infinity loop gain above 1.
  A3  Resource aliasing.  Two packages each individually inside the shared
      energy budget can jointly overdraw it unless the budget is split as a
      linear resource (no aliasing); separation makes the overdraw visible.

The numbers are properties of the stated linear models, not measured robots.
"""
import json
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "commons_small_gain_results.json")


def rho(A):
    """Spectral radius of a nonnegative gain matrix."""
    return float(max(abs(np.linalg.eigvals(np.asarray(A, dtype=float)))))


def simulate_impulse(A, T=80):
    """x_{t+1} = A x_t + e_0 (impulse at t=0); return response stats."""
    A = np.asarray(A, dtype=float)
    n = A.shape[0]
    x = np.zeros(n)
    xs = []
    for t in range(T):
        xs.append(float(np.max(np.abs(x))))
        x = A @ x + (np.eye(n)[0] if t == 0 else 0.0)
    early = max(xs[5:20])
    late = max(xs[-15:])
    growth = late / early if early > 0 else float("inf")
    return {
        "final_norm": xs[-1],
        "peak_norm": max(xs),
        "tail_norm": late,
        "early_norm": early,
        "tail_over_early": growth,
        "diverges": bool(growth > 2.0 or late > 1e3),
    }


def second_order_mag(k, wn, zeta, omegas):
    """|H(jw)| for H(s)=k*wn^2/(s^2+2*zeta*wn*s+wn^2)."""
    omegas = np.asarray(omegas, dtype=float)
    num = k * wn * wn
    den = np.sqrt((wn * wn - omegas ** 2) ** 2
                  + (2.0 * zeta * wn * omegas) ** 2)
    return num / den


def hinf(k, wn, zeta, n=20000):
    omegas = np.linspace(0.0, 4.0 * wn, n)
    mag = second_order_mag(k, wn, zeta, omegas)
    return float(np.max(mag)), float(omegas[int(np.argmax(mag))])


def edge_gain_matrix(n, weights):
    """weights: dict {(i,j): gain}."""
    A = np.zeros((n, n))
    for (i, j), w in weights.items():
        A[i, j] = w
    return A


def _shapley(players, value):
    """Exact Shapley values for a small player set (n <= ~12)."""
    from itertools import combinations
    n = len(players)
    fact = [math.factorial(i) for i in range(n + 1)]
    phi = {p: 0.0 for p in players}
    for p in players:
        rest = [q for q in players if q != p]
        for s in range(len(rest) + 1):
            w = fact[s] * fact[n - s - 1] / fact[n]
            for combo in combinations(rest, s):
                S = set(combo)
                phi[p] += w * (value(S | {p}) - value(S))
    return phi


def main():
    # ---------------------------------------------------------------- A1 ----
    # Complete 3-node off-diagonal graph, every edge gain 0.9 (< 1).
    w_fan = {(i, j): 0.9 for i in range(3) for j in range(3) if i != j}
    A_fan = edge_gain_matrix(3, w_fan)
    a1 = {
        "edges": {f"{i}->{j}": w for (i, j), w in w_fan.items()},
        "max_edge_gain": max(w_fan.values()),
        "all_edges_below_1": bool(max(w_fan.values()) < 1.0),
        "spectral_radius": rho(A_fan),
        "small_gain_holds": bool(rho(A_fan) < 1.0),
        **simulate_impulse(A_fan),
    }

    # ---------------------------------------------------------------- A2 ----
    g = 0.9
    cycle = {(0, 1): g, (1, 2): g, (2, 0): g}
    A_cycle = edge_gain_matrix(3, cycle)
    vir = dict(cycle)
    vir[(0, 2)] = 0.8  # new optional "monitoring/telemetry" edge (minor bump)
    A_vir = edge_gain_matrix(3, vir)
    a2_graph = {
        "baseline_edges": {f"{i}->{j}": w for (i, j), w in cycle.items()},
        "baseline_rho": rho(A_cycle),
        "baseline_small_gain_holds": bool(rho(A_cycle) < 1.0),
        "upgraded_edges": {f"{i}->{j}": w for (i, j), w in vir.items()},
        "upgraded_rho": rho(A_vir),
        "upgraded_small_gain_holds": bool(rho(A_vir) < 1.0),
        "static_semver_check_accepts": True,
        "gain_aware_lockfile_accepts": bool(rho(A_vir) < 1.0),
        "baseline_response": simulate_impulse(A_cycle),
        "upgraded_response": simulate_impulse(A_vir),
    }

    # A2 dynamic manifestation: same DC gain, lower damping -> Hinf loop > 1.
    k, wn = 0.95, 10.0
    z_base, z_upg = 0.90, 0.20
    h_base, w_base = hinf(k, wn, z_base)
    h_upg, w_upg = hinf(k, wn, z_upg)
    loop_base = h_base * h_base          # identical edges, 2-cycle
    loop_upg = hinf(k, wn, z_upg)[0] * hinf(k, wn, z_base)[0]
    # evaluate the exact sup of the product on a grid (peaks may not coincide)
    grid = np.linspace(0.0, 4.0 * wn, 40000)
    prod_upg = float(np.max(second_order_mag(k, wn, z_upg, grid)
                            * second_order_mag(k, wn, z_base, grid)))
    # mitigation: restore damping on the upgraded edge
    loop_fix = hinf(k, wn, z_base)[0] * hinf(k, wn, z_base)[0]
    a2_dyn = {
        "dc_gain": k,
        "wn": wn,
        "baseline_zeta": z_base,
        "upgrade_zeta": z_upg,
        "baseline_Hinf": h_base,
        "upgrade_Hinf": h_upg,
        "baseline_loop_sup": loop_base,
        "upgrade_loop_sup": prod_upg,
        "baseline_small_gain_holds": bool(loop_base < 1.0),
        "upgrade_small_gain_holds": bool(prod_upg < 1.0),
        "dc_gain_unchanged_by_upgrade": True,
        "mitigation_zeta_restored_loop_sup": loop_fix,
        "mitigation_small_gain_holds": bool(loop_fix < 1.0),
        "reason": ("static envelope (DC gain) is unchanged, so a semver / "
                   "assume-guarantee inclusion check passes; only the H-inf "
                   "gain (damping / resonance) crosses the small-gain bound"),
    }

    # ---------------------------------------------------------------- A3 ----
    budget = 100.0
    demands = [60.0, 60.0]
    a3 = {
        "shared_tank_budget": budget,
        "per_package_peak_draw": demands,
        "each_package_within_budget": bool(all(d <= budget for d in demands)),
        "joint_peak_draw": sum(demands),
        "aliasing_overdraw": max(0.0, sum(demands) - budget),
        "separated_budget_per_package": budget / len(demands),
        "separation_makes_overdraw_visible": bool(
            any(d > budget / len(demands) for d in demands)),
        "feasible_example": {
            "demands": [40.0, 40.0],
            "joint": 80.0,
            "within_budget": True,
        },
    }

    # ---------------------------------------------------------- attribution ---
    edges = {
        "e01": (0, 1, 0.9),
        "e12": (1, 2, 0.9),
        "e20": (2, 0, 0.9),
        "e02": (0, 2, 0.8),
    }
    names = list(edges)

    def value(S):
        w = {edges[e][:2]: edges[e][2] for e in S}
        A = edge_gain_matrix(3, w)
        return max(0.0, rho(A) - 1.0) if len(w) else 0.0

    phi = _shapley(names, value)
    total = sum(phi.values()) or 1.0
    attribution = {
        "edges": {e: {"from": edges[e][0], "to": edges[e][1],
                      "gain": edges[e][2]} for e in names},
        "full_graph_rho": rho(edge_gain_matrix(
            3, {edges[e][:2]: edges[e][2] for e in names})),
        "violation_functional": "max(0, rho(G_S) - 1)",
        "shapley": phi,
        "shapley_share": {e: phi[e] / total for e in names},
    }

    result = {
        "note": ("synthetic mechanism check; declared linear gain models, "
                 "not benchmark robot data"),
        "small_gain_condition": "rho(Gamma) < 1",
        "A1_node_safe_seam_unsound": a1,
        "A2_semver_refinement_paradox": {
            "graph": a2_graph,
            "dynamic": a2_dyn,
        },
        "A3_resource_aliasing": a3,
        "attribution_shapley": attribution,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({
        "A1_rho": a1["spectral_radius"],
        "A1_diverges": a1["diverges"],
        "A2_base_rho": a2_graph["baseline_rho"],
        "A2_upg_rho": a2_graph["upgraded_rho"],
        "A2_upg_diverges": a2_graph["upgraded_response"]["diverges"],
        "A2_dyn_base_loop": a2_dyn["baseline_loop_sup"],
        "A2_dyn_upg_loop": a2_dyn["upgrade_loop_sup"],
        "A3_overdraw": a3["aliasing_overdraw"],
        "shapley": phi,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
