from __future__ import annotations
import numpy as np
from collections import deque

__all__ = [
    "label_components_4",
    "label_components_4_min_size",
    "remove_small_regions",
    "neighbor_count_4",
    "remove_isolated",
    "cityblock_distance",
    "compute_shore_mask",
    "nearest_true_bfs",
    "fill_missing_by_nearest_4",
    "binary_dilate_4",
    "binary_erode_4",
    "compact_labels",
    "prune_by_area",
]

def label_components_4(mask: np.ndarray) -> np.ndarray:
    m = mask.astype(bool, copy=False)
    H, W = m.shape
    labels = np.full((H, W), -1, dtype=np.int32)
    cur = 0
    for i in range(H):
        for j in range(W):
            if m[i, j] and labels[i, j] == -1:
                _bfs_fill_4(m, labels, i, j, cur)
                cur += 1
    return labels

def label_components_4_min_size(mask: np.ndarray, min_size: int) -> np.ndarray:
    labels = label_components_4(mask)
    if labels.max() < 0:
        return labels
    areas = np.bincount(labels[labels >= 0])
    keep = np.zeros_like(areas, dtype=bool)
    keep[areas >= int(max(1, min_size))] = True
    out = labels.copy()
    sel = out >= 0
    out[sel & (~keep[out])] = -1
    return out

def remove_small_regions(mask: np.ndarray, min_size: int) -> np.ndarray:
    labels = label_components_4(mask)
    if labels.max() < 0:
        return mask.astype(bool, copy=False)
    areas = np.bincount(labels[labels >= 0])
    keep = np.zeros_like(areas, dtype=bool)
    keep[areas >= int(max(1, min_size))] = True
    out = np.zeros_like(labels, dtype=bool)
    sel = labels >= 0
    out[sel] = keep[labels[sel]]
    return out

def _bfs_fill_4(mask: np.ndarray, out: np.ndarray, si: int, sj: int, lab: int) -> None:
    H, W = mask.shape
    q = deque([(si, sj)])
    out[si, sj] = lab
    while q:
        i, j = q.popleft()
        for di, dj in ((1,0),(-1,0),(0,1),(0,-1)):
            ni, nj = i + di, j + dj
            if 0 <= ni < H and 0 <= nj < W and mask[ni, nj] and out[ni, nj] == -1:
                out[ni, nj] = lab
                q.append((ni, nj))

def neighbor_count_4(mask: np.ndarray) -> np.ndarray:
    m = mask.astype(bool, copy=False)
    H, W = m.shape
    n = np.zeros((H, W), dtype=np.int16)
    n[1:, :]  += m[:-1, :].astype(np.int16)
    n[:-1, :] += m[1:, :].astype(np.int16)
    n[:, 1:]  += m[:, :-1].astype(np.int16)
    n[:, :-1] += m[:, 1:].astype(np.int16)
    return n

def remove_isolated(mask: np.ndarray, min_neighbors: int = 3) -> np.ndarray:
    m = mask.astype(bool, copy=False)
    n = neighbor_count_4(m)
    keep = ~(m & (n < int(min_neighbors)))
    return (m & keep)

def cityblock_distance(seeds: np.ndarray) -> np.ndarray:
    s = seeds.astype(bool, copy=False)
    H, W = s.shape
    INF = H + W + 5
    dist = np.full((H, W), INF, dtype=np.int32)
    q = deque()
    ys, xs = np.where(s)
    for i, j in zip(ys, xs):
        dist[i, j] = 0
        q.append((i, j))
    while q:
        i, j = q.popleft()
        d = dist[i, j] + 1
        for di, dj in ((1,0),(-1,0),(0,1),(0,-1)):
            ni, nj = i + di, j + dj
            if 0 <= ni < H and 0 <= nj < W and d < dist[ni, nj]:
                dist[ni, nj] = d
                q.append((ni, nj))
    return dist

def compute_shore_mask(water_mask: np.ndarray) -> np.ndarray:
    w = water_mask.astype(bool, copy=False)
    H, W = w.shape
    shore = np.zeros((H, W), dtype=bool)
    shore[1:, :]  |= (~w[1:, :] & w[:-1, :])
    shore[:-1, :] |= (~w[:-1, :] & w[1:, :])
    shore[:, 1:]  |= (~w[:, 1:] & w[:, :-1])
    shore[:, :-1] |= (~w[:, :-1] & w[:, 1:])
    return shore

def nearest_true_bfs(mask: np.ndarray, si: int, sj: int):
    m = mask.astype(bool, copy=False)
    H, W = m.shape
    if not (0 <= si < H and 0 <= sj < W):
        return None
    if m[si, sj]:
        return (si, sj, 0)
    seen = np.zeros_like(m, dtype=bool)
    q = deque([(si, sj)])
    seen[si, sj] = True
    dist = 0
    while q:
        dist += 1
        for _ in range(len(q)):
            i, j = q.popleft()
            for di, dj in ((1,0),(-1,0),(0,1),(0,-1)):
                ni, nj = i + di, j + dj
                if 0 <= ni < H and 0 <= nj < W and not seen[ni, nj]:
                    if m[ni, nj]:
                        return (ni, nj, dist)
                    seen[ni, nj] = True
                    q.append((ni, nj))
    return None

def fill_missing_by_nearest_4(ids: np.ndarray, *, missing_val: int = -1) -> np.ndarray:
    arr = np.asarray(ids, dtype=np.int32)
    H, W = arr.shape
    out = arr.copy()

    dist = np.full((H, W), np.iinfo(np.int32).max, dtype=np.int32)
    q = deque()
    ys, xs = np.where(out != int(missing_val))
    for i, j in zip(ys, xs):
        dist[i, j] = 0
        q.append((i, j))

    while q:
        i, j = q.popleft()
        dnext = dist[i, j] + 1
        v = out[i, j]
        for di, dj in ((1,0),(-1,0),(0,1),(0,-1)):
            ni, nj = i + di, j + dj
            if 0 <= ni < H and 0 <= nj < W and dnext < dist[ni, nj]:
                dist[ni, nj] = dnext
                out[ni, nj] = v
                q.append((ni, nj))

    return out

def binary_dilate_4(mask: np.ndarray, iters: int = 1) -> np.ndarray:
    out = mask.astype(bool, copy=False)
    for _ in range(int(max(0, iters))):
        padded = np.pad(out, 1, mode="constant", constant_values=False)
        out = (
            padded[1:-1, 1:-1]
            | padded[:-2, 1:-1] | padded[2:, 1:-1]
            | padded[1:-1, :-2] | padded[1:-1, 2:]
        )
    return out

def binary_erode_4(mask: np.ndarray, iters: int = 1) -> np.ndarray:
    out = mask.astype(bool, copy=False)
    for _ in range(int(max(0, iters))):
        padded = np.pad(out, 1, mode="constant", constant_values=True)
        out = (
            padded[1:-1, 1:-1]
            & padded[:-2, 1:-1] & padded[2:, 1:-1]
            & padded[1:-1, :-2] & padded[1:-1, 2:]
        )
    return out

def compact_labels(labels: np.ndarray) -> np.ndarray:
    lab = np.asarray(labels, dtype=np.int32)
    sel = lab >= 0
    if not sel.any():
        return lab
    uniq = np.unique(lab[sel])
    remap = {int(v): i for i, v in enumerate(uniq.tolist())}
    out = lab.copy()
    out[sel] = np.vectorize(remap.get, otypes=[np.int32])(out[sel])
    return out

def prune_by_area(arr: np.ndarray, min_area: int) -> np.ndarray:
    if arr.dtype == bool or arr.dtype == np.bool_:
        return remove_small_regions(arr, int(min_area))

    lab = np.asarray(arr, dtype=np.int32)
    sel = lab >= 0
    if not sel.any():
        return lab
    areas = np.bincount(lab[sel])
    keep = np.zeros_like(areas, dtype=bool)
    keep[areas >= int(max(1, min_area))] = True
    out = lab.copy()
    out[sel & (~keep[lab[sel]])] = -1
    return out
