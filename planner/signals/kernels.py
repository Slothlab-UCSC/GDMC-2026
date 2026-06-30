# /planner/signals/kernels.py
from __future__ import annotations
import numpy as np

def gaussian1d(r: int) -> np.ndarray:
    r = max(0, int(r))
    if r == 0:
        return np.ones(1, np.float32)
    xs = np.arange(-r, r + 1, dtype=np.float32)
    sigma = (0.5 * r + 1e-9)
    k = np.exp(-(xs ** 2) / (2.0 * sigma * sigma))
    k /= k.sum()
    return k.astype(np.float32)

def gaussian_blur(a: np.ndarray, r: int) -> np.ndarray:
    r = max(0, int(r))
    if r == 0:
        return a.astype(np.float32, copy=False)
    k = gaussian1d(r)
    x = a.astype(np.float32, copy=False)

    pad = r
    xpad = np.pad(x, ((0, 0), (pad, pad)), mode="edge")
    tmp = np.apply_along_axis(lambda v: np.convolve(v, k, mode="same"), 1, xpad)
    tmp = tmp[:, pad:-pad]

    xpad = np.pad(tmp, ((pad, pad), (0, 0)), mode="edge")
    out = np.apply_along_axis(lambda v: np.convolve(v, k, mode="same"), 0, xpad)
    out = out[pad:-pad, :]
    return out.astype(np.float32)

def disk_kernel(r: int) -> np.ndarray:
    r = max(0, int(r))
    y, x = np.ogrid[-r:r+1, -r:r+1]
    mask = (x * x + y * y) <= (r * r + 0.25)
    k = mask.astype(np.float32)
    s = float(k.sum())
    if s > 0:
        k /= s
    return k

def _box1d(r: int) -> np.ndarray:
    r = max(0, int(r))
    k = np.ones(2 * r + 1, np.float32)
    k /= k.size
    return k

def box_blur(a: np.ndarray, r: int) -> np.ndarray:
    r = max(0, int(r))
    if r == 0:
        return a.astype(np.float32, copy=False)
    k = _box1d(r)
    x = a.astype(np.float32, copy=False)

    # along axis 1 (cols)
    pad = r
    xpad = np.pad(x, ((0, 0), (pad, pad)), mode="edge")
    tmp = np.apply_along_axis(lambda v: np.convolve(v, k, mode="same"), 1, xpad)
    tmp = tmp[:, pad:-pad]

    # along axis 0 (rows)
    xpad = np.pad(tmp, ((pad, pad), (0, 0)), mode="edge")
    out = np.apply_along_axis(lambda v: np.convolve(v, k, mode="same"), 0, xpad)
    out = out[pad:-pad, :]
    return out.astype(np.float32)
