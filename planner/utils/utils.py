# planner/utils/utils.py
from __future__ import annotations
import numpy as np

def _as_f32(a):
    try:
        return np.asarray(a, dtype=np.float32, copy=False)
    except TypeError:
        return np.asarray(a, dtype=np.float32)

def clamp01(a):
    return np.clip(a, 0.0, 1.0)

def safe01(a):
    return np.clip(_as_f32(a), 0.0, 1.0)

def minmax01(a, eps: float = 1e-9):
    a = _as_f32(a)
    amin = float(np.nanmin(a))
    amax = float(np.nanmax(a))
    den = (amax - amin) if (amax - amin) > eps else eps
    return np.clip((a - amin) / den, 0.0, 1.0)

def robust_percentile01(a, lo_pct: float = 2.0, hi_pct: float = 98.0, eps: float = 1e-6):
    a = _as_f32(a)
    lo, hi = np.nanpercentile(a, [lo_pct, hi_pct])
    den = (hi - lo) if (hi - lo) > eps else eps
    return np.clip((a - lo) / den, 0.0, 1.0)
