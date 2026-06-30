# planner/utils/metrics.py
from __future__ import annotations
import numpy as np
from typing import Tuple

try:
    from scipy.ndimage import uniform_filter as _uf  
    _HAVE_SCIPY = True
except Exception:
    _HAVE_SCIPY = False

try:
    from ..signals.kernels import box_blur 
except Exception as e:  
    def box_blur(a: np.ndarray, r: int) -> np.ndarray:
        a = a.astype(np.float32, copy=False)
        r = int(max(0, r))
        if r == 0:
            return a
        k = 2*r + 1
        # horizontal
        c = np.pad(a, ((0, 0), (r, r)), mode="edge").cumsum(axis=1, dtype=np.float64)
        h = (c[:, k:] - c[:, :-k]) / float(k)
        # vertical
        c2 = np.pad(h, ((r, r), (0, 0)), mode="edge").cumsum(axis=0, dtype=np.float64)
        v = (c2[k:, :] - c2[:-k, :]) / float(k)
        return v.astype(np.float32)


def local_variance01(height: np.ndarray, radius: int = 3) -> np.ndarray:
    h = height.astype(np.float32, copy=False)
    r = int(max(1, radius))
    if _HAVE_SCIPY:
        size = (2*r + 1, 2*r + 1)
        m   = _uf(h,    size=size, mode="nearest")
        msq = _uf(h*h,  size=size, mode="nearest")
    else:
        m   = box_blur(h,   r)
        msq = box_blur(h*h, r)

    var = np.maximum(msq - m*m, 0.0)
    p95 = float(np.nanpercentile(var, 95.0))
    den = p95 if p95 > 1e-9 else (var.max() + 1e-9)
    return np.clip(var / den, 0.0, 1.0)


def percentile01(vals: np.ndarray, lo_pct: float = 2.0, hi_pct: float = 98.0) -> np.ndarray:
    v = vals.astype(np.float32, copy=False)
    lo, hi = np.nanpercentile(v, [lo_pct, hi_pct])
    den = max(hi - lo, 1e-6)
    return np.clip((v - lo) / den, 0.0, 1.0)
