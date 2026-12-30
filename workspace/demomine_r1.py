#!/usr/bin/env python3
"""Synthetic validation for DemoMine round-1 pipeline (NOT real UniBot data).

Generates a small synthetic multi-task demonstration corpus with known phase
boundaries, injected retries/drops, quality heterogeneity and truncated
episodes, then runs the four mining operators proposed in the artifact section
and prints metrics.
"""
import numpy as np

RNG = np.random.default_rng(20261230)
N_TASKS = 32


def make_task_template(i):
    if i % 4 == 0:
        return ["approach_L", "grasp_L", "approach_R", "grasp_R", "lift", "move", "place", "release"]
    if i % 4 == 1:
        return ["approach", "grasp", "lift", "move", "place", "release"]
    if i % 4 == 2:
        return ["approach", "grasp", "lift", "move", "release"]
    return ["approach", "grasp", "move", "place", "release"]


def phase_dynamics(kind):
    if kind.startswith("approach"):
        return 0.90, 0.85, (18, 45)
    if kind.startswith("grasp"):
        return 0.12, 0.12, (15, 35)
    if kind == "lift":
        return 0.15, 0.55, (12, 28)
    if kind == "move":
        return 0.15, 0.80, (20, 50)
    if kind == "place":
        return 0.15, 0.35, (18, 40)
    if kind == "release":
        return 0.90, 0.08, (12, 28)
    raise ValueError(kind)


def gen_episode(template, bad):
    """bad in [0,1] controls noise / artifacts / reversals / retries / truncation."""
    # occasional truncated demonstration (low quality, incomplete)
    if RNG.random() < 0.05 + 0.25 * bad and len(template) >= 4:
        k_drop = int(RNG.integers(1, 3))
        active_template = template[:max(3, len(template) - k_drop)]
    else:
        active_template = template
    prog_true = len(active_template) / len(template)

    segments = []  # (kind, duration_override, failed)
    for kind in active_template:
        if kind.startswith("grasp") and RNG.random() < 0.10 + 0.35 * bad:
            segments.append((kind, int(RNG.integers(12, 22)), True))
            segments.append(("approach", int(RNG.integers(10, 20)), False))
            segments.append((kind, int(RNG.integers(15, 30)), False))
        else:
            segments.append((kind, None, False))

    w_list, c_list, v_list, p_list, stall_list = [], [], [], [], []
    gt_boundaries, retry_events = [], []
    pos = np.zeros(3)
    t = 0
    n_reversals = 0
    n_pauses = 0
    for s_idx, (kind, dur_override, failed) in enumerate(segments):
        if s_idx > 0:
            gt_boundaries.append(t)
        tw, spd, (lo, hi) = phase_dynamics(kind)
        dur = dur_override if dur_override is not None else int(RNG.integers(lo, hi + 1))
        if kind.startswith("grasp") and not failed:
            w_seg = np.linspace(0.90, 0.12, dur) + RNG.normal(0, 0.01, dur)
            c_seg = np.full(dur, 0.10)
        elif kind.startswith("grasp") and failed:
            w_seg = np.full(dur, 0.88) + RNG.normal(0, 0.015, dur)
            c_seg = np.full(dur, 0.10)
        elif kind == "release":
            w_seg = np.linspace(0.12, 0.90, dur) + RNG.normal(0, 0.01, dur)
            c_seg = np.full(dur, 0.90)
        else:
            w_seg = np.full(dur, tw) + RNG.normal(0, 0.012, dur)
            c_seg = np.full(dur, tw)
        v_seg = np.abs(RNG.normal(spd, 0.08 + 0.15 * bad, dur))
        if kind.startswith("approach"):
            direction = RNG.normal(size=3)
            direction /= np.linalg.norm(direction) + 1e-9
        elif kind == "move":
            direction = RNG.normal(size=3)
            direction /= np.linalg.norm(direction) + 1e-9
        else:
            direction = np.array([0.0, 0.0, 1.0 if kind == "lift" else 0.0])
        # occasional reversals on low quality: flip sign for 2 frames
        if RNG.random() < 0.10 + 0.60 * bad and dur > 8:
            rev = int(RNG.integers(2, max(3, min(8, dur - 3))))
            v_seg[rev:rev + 2] *= -1.0
            n_reversals += 1
        stall_mask = np.zeros(dur, dtype=bool)
        # artifact pause on low quality
        if RNG.random() < 0.06 + 0.45 * bad and dur > 10:
            a = int(RNG.integers(0, dur - 6))
            v_seg[a:a + 5] = 0.01
            stall_mask[a:a + 5] = True
            n_pauses += 1
        if kind == "release":
            stall_mask[:] = True  # quasi-static release is a slow phase
        for _ in range(dur):
            pos = pos + direction * abs(spd) * 0.01
            p_list.append(pos.copy())
        w_list.append(w_seg)
        c_list.append(c_seg)
        v_list.append(v_seg)
        stall_list.append(stall_mask)
        if failed:
            retry_events.append(("empty_grasp", t, t + dur))
        t += dur
    # occasional drop during a move phase on low quality
    if RNG.random() < 0.04 + 0.25 * bad:
        cand = [i for i, (k, _, _) in enumerate(segments) if k == "move"]
        if cand:
            off = 0
            for i, (k, _, _) in enumerate(segments):
                dur = len(w_list[i])
                if i == cand[0] and dur > 10:
                    a = dur // 2
                    for j in range(a, min(a + 5, dur)):
                        w_list[i][j] = 0.88
                    retry_events.append(("drop", off + a, off + min(a + 5, dur)))
                    break
                off += dur
    w = np.clip(np.concatenate(w_list), 0.0, 1.0)
    c = np.clip(np.concatenate(c_list), 0.0, 1.0)
    v = np.concatenate(v_list)
    p = np.asarray(p_list)
    T = len(w)
    durations = [len(x) for x in w_list]
    phase_idx = np.zeros(T, dtype=int)
    acc = 0
    for i, d in enumerate(durations):
        phase_idx[acc:acc + d] = i
        acc += d
    K = len(durations)
    starts = np.cumsum([0] + durations[:-1])
    local = np.arange(T) - np.repeat(starts, durations)
    p_true = (phase_idx + local / np.repeat(durations, durations)) / K

    rev_rate = float(np.mean(np.abs(np.diff(np.sign(v))) > 0)) if T > 1 else 0.0
    hold_mask = (c < 0.35)
    hold_true = float(np.mean(w[hold_mask] < 0.35)) if hold_mask.any() else 0.0
    pause_frac = float(np.mean(np.concatenate(stall_list)))
    q_true = float(np.clip(
        0.40 * prog_true
        + 0.25 * np.clip(1.0 - rev_rate / 0.08, 0, 1)
        + 0.20 * hold_true
        + 0.15 * (1.0 - np.clip(pause_frac * 8.0, 0, 1)),
        0.0, 1.0))
    return {
        "w": w, "c": c, "v": v, "p": p, "T": T,
        "gt_boundaries": np.asarray(gt_boundaries, dtype=int),
        "retry_events": retry_events,
        "K": K, "p_true": p_true, "q_true": q_true,
        "stall_mask": np.concatenate(stall_list),
        "rev_rate": rev_rate,
    }


def moving_average(x, k=3):
    if len(x) < k:
        return x
    return np.convolve(x, np.ones(k) / k, mode="same")


def detect_boundaries(ep, threshold=1.60, min_dist=10, tol=4):
    w, c, v = ep["w"], ep["c"], ep["v"]
    dw = np.abs(np.diff(w, prepend=w[0]))
    dc = np.abs(np.diff(c, prepend=c[0]))
    dv = np.abs(np.diff(np.abs(v), prepend=abs(v[0])))

    def norm(x):
        s = np.percentile(x, 95)
        return x / (s + 1e-9)

    sig = 1.0 * norm(dw) + 0.7 * norm(dc) + 0.8 * norm(dv)
    sig = moving_average(sig, 3)
    peaks = []
    for i in range(1, len(sig) - 1):
        if sig[i] >= threshold and sig[i] >= sig[i - 1] and sig[i] >= sig[i + 1]:
            if not peaks or i - peaks[-1] >= min_dist:
                peaks.append(i)
            elif sig[i] > sig[peaks[-1]]:
                peaks[-1] = i
    det = np.asarray(peaks, dtype=int)
    gt = ep["gt_boundaries"]
    used = np.zeros(len(det), dtype=bool)
    tp = 0
    for g in gt:
        if len(det) == 0:
            break
        d = np.abs(det - g)
        j = int(np.argmin(d))
        if d[j] <= tol and not used[j]:
            used[j] = True
            tp += 1
    prec = tp / max(len(det), 1)
    rec = tp / max(len(gt), 1)
    f1 = 2 * prec * rec / max(prec + rec, 1e-9)
    return det, prec, rec, f1


def detect_retries(ep):
    w, c = ep["w"], ep["c"]
    T = ep["T"]
    events = []
    # empty grasp: sustained close command but width did not decrease
    i = 0
    while i < T - 5:
        if c[i] < 0.30:
            j = i
            while j < T and c[j] < 0.30:
                j += 1
            run_len = j - i
            dw = w[j - 1] - w[i]
            if run_len >= 6 and dw > -0.25:
                k = j
                while k < T and c[k] < 0.50 and k - j < 30:
                    k += 1
                events.append(("empty_grasp", i, k))
            i = j
            continue
        i += 1
    # drop: recently holding (w<0.35) then width jumps open without open cmd
    last_hold = -999
    for t in range(T):
        if w[t] < 0.35:
            last_hold = t
        if (t - last_hold <= 10) and w[t] > 0.65 and np.all(c[max(0, t - 3):t + 1] < 0.55):
            events.append(("drop", t, t))
            last_hold = -999
    return events


def match_events(det, gt, tol=12):
    used = set()
    tp = 0
    for d in det:
        for j, g in enumerate(gt):
            if j in used:
                continue
            if d[0] == g[0] and abs(d[1] - g[1]) <= tol:
                used.add(j)
                tp += 1
                break
    prec = tp / max(len(det), 1)
    rec = tp / max(len(gt), 1)
    f1 = 2 * prec * rec / max(prec + rec, 1e-9)
    return prec, rec, f1, tp


def quality_score(ep, phase_count_med):
    w, c, v = ep["w"], ep["c"], ep["v"]
    rev = float(np.mean(np.abs(np.diff(np.sign(v))) > 0)) if ep["T"] > 1 else 0.0
    hold_mask = (c < 0.35)
    hold = float(np.mean(w[hold_mask] < 0.35)) if hold_mask.any() else 0.0
    pause = float(np.mean(v < 0.05))
    det, _, _, _ = detect_boundaries(ep)
    prog = float(np.clip((len(det) + 1) / max(phase_count_med, 1), 0, 1))
    smooth = float(np.clip(1.0 - rev / 0.08, 0, 1))
    art = float(np.clip(pause * 8.0, 0, 1))
    q = 0.40 * prog + 0.25 * smooth + 0.20 * hold + 0.15 * (1 - art)
    return float(np.clip(q, 0, 1))


def spearman(a, b):
    ra = np.argsort(np.argsort(a)).astype(float)
    rb = np.argsort(np.argsort(b)).astype(float)
    ra -= ra.mean()
    rb -= rb.mean()
    return float(np.sum(ra * rb) / (np.linalg.norm(ra) * np.linalg.norm(rb) + 1e-9))


def auroc(scores, labels):
    scores = np.asarray(scores, float)
    labels = np.asarray(labels, bool)
    pos, neg = scores[labels], scores[~labels]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    allv = np.concatenate([pos, neg])
    order = np.argsort(allv)
    ranks = np.empty(len(allv), float)
    ranks[order] = np.arange(1, len(allv) + 1)
    vals, inv, counts = np.unique(allv, return_inverse=True, return_counts=True)
    for idx, cnt in enumerate(counts):
        if cnt > 1:
            ranks[inv == idx] = np.mean(ranks[inv == idx])
    r_pos = ranks[:len(pos)].sum()
    return float((r_pos - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def main():
    templates = [make_task_template(i) for i in range(N_TASKS)]
    n_eps = RNG.integers(20, 100, size=N_TASKS)
    task_bad_mean = RNG.beta(1.5, 4.5, size=N_TASKS)
    episodes, ep_task = [], []
    for t in range(N_TASKS):
        for _ in range(n_eps[t]):
            bad = float(np.clip(RNG.normal(task_bad_mean[t], 0.10), 0.0, 1.0))
            ep = gen_episode(templates[t], bad)
            ep["task"] = t
            episodes.append(ep)
            ep_task.append(t)
    ep_task = np.asarray(ep_task)
    print(f"synthetic episodes={len(episodes)} tasks={N_TASKS} "
          f"eps/task min={n_eps.min()} med={int(np.median(n_eps))} max={n_eps.max()}")

    all_p, all_r, all_f = [], [], []
    for ep in episodes:
        _, p, r, f = detect_boundaries(ep)
        all_p.append(p); all_r.append(r); all_f.append(f)
    print(f"[phase] boundary P={np.mean(all_p):.3f} R={np.mean(all_r):.3f} F1={np.mean(all_f):.3f} "
          f"(median F1={np.median(all_f):.3f})")

    det_by_type = {"empty_grasp": [], "drop": []}
    gt_by_type = {"empty_grasp": [], "drop": []}
    for ep in episodes:
        d = detect_retries(ep)
        for typ in det_by_type:
            det_by_type[typ].extend([x for x in d if x[0] == typ])
            gt_by_type[typ].extend([x for x in ep["retry_events"] if x[0] == typ])
    for typ in det_by_type:
        p, r, f, tp = match_events(det_by_type[typ], gt_by_type[typ])
        print(f"[retry:{typ}] det={len(det_by_type[typ])} gt={len(gt_by_type[typ])} "
              f"P={p:.3f} R={r:.3f} F1={f:.3f}")

    phase_med = {t: int(np.median([e["K"] for e in episodes if e["task"] == t])) for t in range(N_TASKS)}
    q_hat = np.array([quality_score(e, phase_med[e["task"]]) for e in episodes])
    q_true = np.array([e["q_true"] for e in episodes])
    print(f"[quality] Spearman(q_hat,q_true)={spearman(q_hat, q_true):.3f} "
          f"Pearson={np.corrcoef(q_hat, q_true)[0,1]:.3f}")

    n_t = n_eps.astype(float)
    m_t = np.array([q_true[ep_task == t].mean() for t in range(N_TASKS)])
    w_plain = np.sqrt(n_t)
    w_q = np.sqrt(n_t) * m_t ** 0.5
    exp_plain = float(np.sum(w_plain / w_plain.sum() * m_t))
    exp_q = float(np.sum(w_q / w_q.sum() * m_t))
    print(f"[sampling] task mean quality min={m_t.min():.3f} med={np.median(m_t):.3f} max={m_t.max():.3f}; "
          f"expected sampled quality sqrt={exp_plain:.4f} q-sqrt={exp_q:.4f} "
          f"delta={exp_q-exp_plain:+.4f}; min task weight share {np.min(w_q/w_q.sum()):.4f}")

    total_windows = sum(e["T"] for e in episodes)
    trans_windows = 0
    for ep in episodes:
        near = np.zeros(ep["T"], dtype=bool)
        for b in ep["gt_boundaries"]:
            near[max(0, b - 5):min(ep["T"], b + 5)] = True
        trans_windows += int(near.sum())
    base_frac = trans_windows / total_windows
    upweight = 5.0
    ptbs_frac = upweight * trans_windows / (upweight * trans_windows + (total_windows - trans_windows))
    print(f"[PTBS] transition windows={trans_windows}/{total_windows} ({base_frac:.3%}) -> "
          f"upweight x{upweight:g} effective share={ptbs_frac:.3%}")

    scores, labels = [], []
    for ep in episodes:
        v = ep["v"]
        stall_mask = ep["stall_mask"]
        T = ep["T"]
        for t in range(10, T - 1):
            recent_v = float(np.mean(np.abs(v[t - 9:t + 1])))
            scores.append(-recent_v)
            labels.append(bool(stall_mask[t]))
    auc = auroc(scores, labels)
    print(f"[progress] stall AUROC={auc:.3f} stall_frac={np.mean(labels):.3%}")


if __name__ == "__main__":
    main()
