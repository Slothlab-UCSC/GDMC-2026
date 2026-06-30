# planner/signals/distance.py
from __future__ import annotations
import numpy as np
from typing import Iterable, Tuple

IJ = Tuple[int, int]

def cityblock_distance(a: IJ, b: IJ) -> int:
    return abs(int(a[0]) - int(b[0])) + abs(int(a[1]) - int(b[1]))

def euclid_distance(a: IJ, b: IJ) -> float:
    di = float(a[0]) - float(b[0])
    dj = float(a[1]) - float(b[1])
    return (di * di + dj * dj) ** 0.5

def distance_field_from_points(shape: Tuple[int, int], points: Iterable[IJ]) -> np.ndarray:
    H, W = int(shape[0]), int(shape[1])
    pts = [(int(pi), int(pj)) for (pi, pj) in points]
    if not pts:
        return np.full((H, W), np.inf, np.float32)

    ii = np.arange(H, dtype=np.int32)[:, None]
    jj = np.arange(W, dtype=np.int32)[None, :]
    best = np.full((H, W), 1 << 30, np.int32)
    for (pi, pj) in pts:
        d = np.abs(ii - pi) + np.abs(jj - pj)
        best = np.minimum(best, d)
    return best.astype(np.float32)
