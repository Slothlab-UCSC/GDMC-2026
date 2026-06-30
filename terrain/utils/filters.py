from __future__ import annotations
import numpy as np

__all__ = [
    "ensure_odd",
    "auto_kernel_size",
    "box_blur_reflect",
    "box_mean_and_var",
    "median3x3_reflect",
    "normalize_to_01",
]

def ensure_odd(k: int) -> int:
    k = int(k)
    if k < 1:
        k = 1
    return k if (k % 2 == 1) else (k + 1)

def auto_kernel_size(k: int, *, minimum: int = 1) -> int:
    k = max(int(k), int(minimum))
    return ensure_odd(k)

def _pad_reflect_2d(a: np.ndarray, r: int) -> np.ndarray:
    a = np.asarray(a)
    assert a.ndim == 2, "box_* filters expect 2D arrays"
    return np.pad(a, ((r, r), (r, r)), mode="reflect")

def box_blur_reflect(a: np.ndarray, k: int) -> np.ndarray:
    k = ensure_odd(k)
    r = k // 2
    af = np.ascontiguousarray(a, dtype=np.float32)
    p = _pad_reflect_2d(af, r)

    # integral image with leading zero row/col
    ii = np.zeros((p.shape[0] + 1, p.shape[1] + 1), dtype=np.float32)
    ii[1:, 1:] = p.cumsum(axis=0).cumsum(axis=1)

    H, W = af.shape
    i0 = np.arange(H, dtype=np.int32)[:, None] + 1
    j0 = np.arange(W, dtype=np.int32)[None, :] + 1
    i1, j1 = i0 + 2 * r, j0 + 2 * r

    s = ii[i1, j1] - ii[i0 - 1, j1] - ii[i1, j0 - 1] + ii[i0 - 1, j0 - 1]
    return (s / float(k * k)).astype(np.float32)

def box_mean_and_var(a: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
    af = np.ascontiguousarray(a, dtype=np.float32)
    m = box_blur_reflect(af, k)
    v = box_blur_reflect(af * af, k) - m * m
    np.maximum(v, 0.0, out=v)
    return m, v

def median3x3_reflect(a: np.ndarray) -> np.ndarray:
    af = np.ascontiguousarray(a, dtype=np.float32)
    H, W = af.shape
    p = np.pad(af, ((1, 1), (1, 1)), mode="reflect")
    tiles = [p[1+di:1+di+H, 1+dj:1+dj+W] for di in (-1, 0, 1) for dj in (-1, 0, 1)]
    return np.median(np.stack(tiles, axis=-1), axis=-1).astype(np.float32)

def normalize_to_01(a: np.ndarray) -> np.ndarray:
    af = np.asarray(a, dtype=np.float32)
    if af.size == 0:
        return af.copy()
    amax = float(af.max())
    return (af / amax).astype(np.float32) if amax > 0.0 else af.copy()

def _gaussian_kernel1d(sigma: float, *, radius: int | None = None) -> np.ndarray:
    sigma = float(max(1e-6, sigma))
    if radius is None:
        radius = int(max(1, round(3.0 * sigma)))  # covers ~99.7% mass
    x = np.arange(-radius, radius + 1, dtype=np.float32)
    k = np.exp(-(x * x) / (2.0 * sigma * sigma))
    k /= float(k.sum())
    return k.astype(np.float32)

def gaussian_blur_reflect(a: np.ndarray, sigma: float, *, radius: int | None = None) -> np.ndarray:
    af = np.ascontiguousarray(a, dtype=np.float32)
    H, W = af.shape
    k = _gaussian_kernel1d(sigma, radius=radius)
    r = (len(k) - 1) // 2

    # Horizontal pass
    ph = np.pad(af, ((0, 0), (r, r)), mode="reflect")
    tmp = np.empty_like(af, dtype=np.float32)
    for i in range(H):
        tmp[i] = np.convolve(ph[i], k, mode="valid")

    # Vertical pass
    pv = np.pad(tmp, ((r, r), (0, 0)), mode="reflect")
    out = np.empty_like(af, dtype=np.float32)
    for j in range(W):
        out[:, j] = np.convolve(pv[:, j], k, mode="valid")

    return out