"""Shared helpers for SC2M-8 (TEMPO-GRAPH / UniBot-V4) mechanism checks.

These scripts are *mechanism checks* on declared synthetic generative models.
They are NOT benchmark evidence about the real competition simulator.
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_PYLIBS = os.path.abspath(os.path.join(_HERE, '..', '..', '.pylibs'))
if os.path.isdir(_PYLIBS) and _PYLIBS not in sys.path:
    sys.path.insert(0, _PYLIBS)

import json  # noqa: E402

import numpy as np  # noqa: E402


def bootstrap_ci(x, n_boot=4000, alpha=0.05, seed=0):
    """Percentile bootstrap CI for the mean of x."""
    x = np.asarray(x, dtype=float)
    if x.size == 0:
        return float('nan'), float('nan'), float('nan')
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, x.size, size=(n_boot, x.size))
    means = x[idx].mean(axis=1)
    lo, hi = np.quantile(means, [alpha / 2.0, 1.0 - alpha / 2.0])
    return float(x.mean()), float(lo), float(hi)


def paired_ci(diff, n_boot=4000, alpha=0.05, seed=1):
    """Bootstrap CI for the mean paired difference (same seeds across arms)."""
    return bootstrap_ci(diff, n_boot=n_boot, alpha=alpha, seed=seed)


def softmax(z):
    z = np.asarray(z, dtype=float)
    z = z - z.max()
    e = np.exp(z)
    return e / e.sum()


def save_json(name, obj):
    path = os.path.join(_HERE, name)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
    print('[saved] ' + path)
    return path


def fmt_ci(triple, scale=1.0, prec=4):
    m, lo, hi = triple
    return '%+.*f [%+.*f, %+.*f]' % (prec, m * scale, prec, lo * scale,
                                    prec, hi * scale)
