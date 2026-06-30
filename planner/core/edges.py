from __future__ import annotations
from typing import Dict, List, Tuple, Any
import numpy as np

SiteLike = Any

def build_edges(
    sites: List[SiteLike],
    env,
    cfg: Dict[str, object],
    seed_edges: List[Tuple[int, int, str]] | None = None,
) -> List[Tuple[int, int, str]]:
    n = len(sites)
    if n <= 1:
        return []

    caps_cfg = cfg.get("ROLE_DEGREE_CAPS", {
        "hub": 4, "shelter": 3, "trade": 3, "materials": 3, "sustenance": 3, "defense": 3
    }) or {}

    def cap_for_site(s: SiteLike) -> int:
        base = int(caps_cfg.get(getattr(s, "role", ""), 3))
        variant = str(getattr(s, "variant", "") or "")
        notes = getattr(s, "notes", {}) or {}
        if variant in ("isolated_outpost", "watch_post") or bool(notes.get("remote_outpost")) or bool(notes.get("isolated")):
            base = min(base, 2)
        return max(0, base)

    def max_radius(a: str, b: str) -> int:
        A, B = sorted([a, b])
        if A == "sustenance" and B in ("hub", "shelter"): return int(cfg.get("LINK_R_FOOD", 160))
        if A == "materials"  and B in ("hub", "shelter"): return int(cfg.get("LINK_R_JOB", 160))
        if A == "defense"    and B in ("hub", "shelter"): return int(cfg.get("LINK_R_JOB", 160))
        if A == "trade"      and B in ("hub", "shelter"): return int(cfg.get("LINK_R_TRADE", 240))
        return int(cfg.get("LINK_R_JOB", 160))

    def edge_kind(a: str, b: str) -> str:
        if a == "shelter" and b == "shelter":
            return "road"
        s = {a, b}
        if "trade" in s: return "trade"
        if "sustenance" in s: return "food"
        return "job"

    def xz(i: int) -> Tuple[int, int]:
        return sites[i].xz

    def ij_from_xz(x: int, z: int) -> Tuple[int, int]:
        return env.xz_to_ij(x, z) if hasattr(env, "xz_to_ij") else (z - env.zmin, x - env.xmin)

    L = env.layers if hasattr(env, "layers") else getattr(env, "terrain").layers
    slope  = L.get("slope", None)
    water  = L.get("water_mask", None)
    shore  = L.get("shore_mask", None)
    flat   = L.get("flatness", None)
    valley = L.get("valley_mask", None)

    ref = None
    for k in ("slope", "water_mask", "shore_mask", "height", "elev_norm"):
        if isinstance(L.get(k), np.ndarray):
            ref = L[k]; break
    if ref is None:
        raise ValueError("edges.build_edges: cannot infer (H,W) from terrain layers.")
    H, W = ref.shape

    def _as01(a): return a.astype(np.float32, copy=False)
    slope = _as01(slope) if isinstance(slope, np.ndarray) else np.zeros((H, W), np.float32)
    water = water.astype(bool, copy=False) if isinstance(water, np.ndarray) else np.zeros((H, W), bool)
    shore = shore.astype(bool, copy=False) if isinstance(shore, np.ndarray) else np.zeros((H, W), bool)
    flat  = _as01(flat)  if isinstance(flat,  np.ndarray) else None
    valley= valley.astype(bool, copy=False)  if isinstance(valley, np.ndarray) else None

    def seg_cost(u: int, v: int) -> float:
        xu, zu = xz(u); xv, zv = xz(v)
        iu, ju = ij_from_xz(xu, zu); iv, jv = ij_from_xz(xv, zv)
        if not (0 <= iu < H and 0 <= ju < W and 0 <= iv < H and 0 <= jv < W):
            return float("inf")

        di, dj = abs(iv - iu), abs(jv - ju)
        si, sj = (1 if iu < iv else -1), (1 if ju < jv else -1)
        err = di - dj; i, j = iu, ju

        s_vals = []; f_vals = []; v_hits = 0; w_hits = 0; sh_hits = 0
        while True:
            if not (0 <= i < H and 0 <= j < W): return float("inf")
            s_vals.append(float(slope[i, j]))
            if isinstance(flat, np.ndarray): f_vals.append(float(flat[i, j]))
            if isinstance(valley, np.ndarray) and valley[i, j]: v_hits += 1
            if water[i, j]: w_hits += 1
            elif shore[i, j]: sh_hits += 1
            if i == iv and j == jv: break
            e2 = 2 * err
            if e2 > -dj: err -= dj; i += si
            if e2 <  di: err += di; j += sj

        length = float(np.hypot(xu - xv, zu - zv))
        s_mean = float(np.mean(s_vals)) if s_vals else 0.0
        f_mean = float(np.mean(f_vals)) if f_vals else 0.5
        length_term = 0.02 * length
        water_pen   = 15.0 * (w_hits > 0) + 3.0 * sh_hits
        slope_pen   = 8.0 * s_mean
        flat_bonus  = -2.5 * f_mean
        valley_bonus= -3.5 * (v_hits / max(1, len(s_vals))) if isinstance(valley, np.ndarray) else 0.0
        return max(0.0, length_term + slope_pen + water_pen + flat_bonus + valley_bonus)

    C: List[Tuple[float, int, int, str]] = []
    for i, si in enumerate(sites):
        xi, zi = xz(i)
        for j in range(i + 1, n):
            sj = sites[j]
            R = max_radius(si.role, sj.role)
            dx = xi - sj.xz[0]; dz = zi - sj.xz[1]
            if dx * dx + dz * dz <= R * R:
                c = seg_cost(i, j)
                if np.isfinite(c):
                    C.append((c, i, j, edge_kind(si.role, sj.role)))
    if not C: 
        for i in range(n):
            best, bd = None, 1e30
            xi, zi = xz(i)
            for j in range(n):
                if i == j: continue
                xj, zj = xz(j)
                d = (xi - xj) ** 2 + (zi - zj) ** 2
                if d < bd: bd, best = d, j
            if best is not None:
                c = seg_cost(i, best)
                if np.isfinite(c):
                    C.append((c, i, best, edge_kind(sites[i].role, sites[best].role)))
    C.sort(key=lambda t: t[0])

    parent = list(range(n)); rank = [0] * n
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra == rb: return False
        if rank[ra] < rank[rb]: parent[ra] = rb
        elif rank[ra] > rank[rb]: parent[rb] = ra
        else: parent[rb] = ra; rank[ra] += 1
        return True

    deg = [0] * n
    cap = [cap_for_site(s) for s in sites]
    chosen: List[Tuple[int, int, str]] = []

    if seed_edges:
        seen = set()
        for u, v, k in seed_edges:
            if u == v: continue
            a, b = (u, v) if u < v else (v, u)
            if (a, b, k) in seen: continue
            seen.add((a, b, k))
            chosen.append((a, b, k))
            union(a, b)
            deg[a] += 1; deg[b] += 1

    neigh: List[List[Tuple[float, int, str]]] = [[] for _ in range(n)]
    for c, i, j, k in C:
        neigh[i].append((c, j, k)); neigh[j].append((c, i, k))
    for i in range(n):
        nbrs = sorted(
            neigh[i],
            key=lambda t: (0 if sites[t[1]].role in ("hub", "shelter") else 1, t[0])
        )
        for c, j, k in nbrs[:3]:
            if deg[i] < cap[i] and deg[j] < cap[j] and union(i, j):
                a, b = (i, j) if i < j else (j, i)
                if (a, b, k) not in chosen:
                    chosen.append((a, b, k))
                    deg[i] += 1; deg[j] += 1
                break

    for c, i, j, k in C:
        if find(i) != find(j) and deg[i] < cap[i] and deg[j] < cap[j] and union(i, j):
            a, b = (i, j) if i < j else (j, i)
            if (a, b, k) not in chosen:
                chosen.append((a, b, k))
                deg[i] += 1; deg[j] += 1

    if bool(cfg.get("EDGES_FORCE_CONNECTED", True)):
        comps = {}
        for v in range(n):
            r = find(v); comps.setdefault(r, []).append(v)
        if len(comps) > 1:
            comp_ids = list(comps.keys())
            for a_idx in range(len(comp_ids) - 1):
                ra = comp_ids[a_idx]
                best = None
                for c, i, j, k in C:
                    if find(i) == ra and find(j) != ra:
                        best = (c, i, j, k); break
                    if find(j) == ra and find(i) != ra:
                        best = (c, j, i, k); break
                if best:
                    _, i, j, k = best
                    ri, rj = find(i), find(j)
                    if ri != rj:
                        parent[ri] = rj  # force union (ignore caps)
                        a, b = (i, j) if i < j else (j, i)
                        if (a, b, k) not in chosen:
                            chosen.append((a, b, k))

    out, seen = [], set()
    for a, b, k in chosen:
        if a > b: a, b = b, a
        key = (a, b, k)
        if key in seen: continue
        seen.add(key)
        out.append((a, b, k))
    return out

__all__ = ["build_edges"]
