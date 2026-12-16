import json, math

out = {"assumptions": {"rate_hz": 30, "eps_net_ms": 5.0, "eps_edge_ms": 5.0,
                       "note": "analytic worst-case shared-backend bound; eps values are placeholders to be measured in T0/E336"}}
rows = []
for Ta in [1, 2, 4, 8, 16]:
    interval = Ta / 30.0 * 1000.0
    usable = interval - 10.0
    row = {"Ta": Ta, "chunk_interval_ms": round(interval, 2),
           "usable_budget_ms": round(usable, 2),
           "reaction_delay_ms": round(interval, 2)}
    for N in [1, 2, 3, 8]:
        row[f"Smax_ms_N{N}"] = round(usable / N, 2)
    row["guard_ok_detect100"] = bool(100.0 + interval <= 300.0)
    row["guard_ok_detect150"] = bool(150.0 + interval <= 300.0)
    row["guard_ok_detect200"] = bool(200.0 + interval <= 300.0)
    rows.append(row)
out["deadline_table"] = rows

out["guard_max_Ta"] = {
    f"detect_{d}ms": max(t for t in range(1, 31) if d + t / 30.0 * 1000.0 <= 300.0)
    for d in [50, 100, 150, 200, 250]
}
out["batching_note"] = {
    "serialized_bound": "R_max = N * S (N ports in flight, FIFO)",
    "batched_bound": "R_max = S_batch + (N-1)*S_batch/B if batched; measured in E331/E332",
    "isolation": "shared handler must be stateless per episode; per-port history/RNG/guard state private",
}
with open('/home/runner/work/xuen/xuen/workspace/exp/u41_cloudmesh_zs_probe_results.json', 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
print(json.dumps(out, ensure_ascii=False, indent=2))
