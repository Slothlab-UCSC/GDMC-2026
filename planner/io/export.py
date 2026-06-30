from __future__ import annotations
import os
from typing import Any, Dict, Optional, Tuple, List

from .json import save_plan_json, save_plan_summary


class _EnvShim:
    """
    Minimal environment adapter for rendering/export, built from the TerrainMap
    and the plan's recorded bounds. Provides:
      - tm / terrain / layers access
      - xmin, zmin, H, W, H_W
      - xz_to_ij / ij_to_xz
      - signals (rehydrated from plan if present)
    This avoids relying on the full planner.core.environment.Environment ctor.
    """
    def __init__(self, tm: Any, bounds: Dict[str, int]):
        self.tm = tm
        self.terrain = tm
        self.layers = (
            getattr(tm, "layers", None)
            if hasattr(tm, "layers")
            else (tm.get("layers") if isinstance(tm, dict) else None)
        )

        self.xmin = int(bounds.get("xmin", 0))
        self.zmin = int(bounds.get("zmin", 0))
        self.H    = int(bounds.get("H", 0))
        self.W    = int(bounds.get("W", 0))

        # renderer may read this if present
        self.signals = None

    @property
    def H_W(self):
        return self.H, self.W

    def xz_to_ij(self, x: int, z: int):
        return int(z - self.zmin), int(x - self.xmin)

    def ij_to_xz(self, i: int, j: int):
        return int(self.xmin + j), int(self.zmin + i)


# ------------------------ overlay helpers ------------------------

def _is_anchor(role: str) -> bool:
    return role in ("hub", "shelter")


def _capacity_estimate(H: int, W: int, cfg: Dict[str, Any]) -> Optional[int]:
    cap_cfg = cfg.get("CAPACITY") or {}
    if not bool(cap_cfg.get("enable", False)):
        return None
    spacing = None
    rs = (cap_cfg.get("role_spacing") or {}).get("shelter")
    if rs is None:
        # fall back to explicit anchor spacing knob, then same-role spacing
        spacing = int(cfg.get("ANCHOR_MIN_SPACING", 0) or 0)
        if spacing <= 0:
            spacing = int((cfg.get("MIN_SPACING_SAME_ROLE") or {}).get("shelter", 0) or 0)
    else:
        spacing = int(rs)
    if spacing <= 0:
        return None
    safety = float(cap_cfg.get("safety_margin", 0.85))
    tiles = float(H) * float(W)
    cell  = float(spacing) * float(spacing)
    # conservative packing factor ~ 0.8, then safety
    factor = 0.8 * safety
    return max(1, int((tiles / cell) * factor))


def _collect_provider_anchor_pairs(plan: Any) -> List[Tuple[Tuple[int, int], Tuple[int, int]]]:
    """
    Produce exactly one (provider->anchor) pair per provider site.
    Uses final edges to prefer existing anchor links; falls back to nearest-anchor by distance.
    """
    sites = getattr(plan, "sites", []) or []
    edges = getattr(plan, "edges", []) or []
    if not sites:
        return []

    anchors = {s.idx for s in sites if _is_anchor(s.role)}
    providers = [s for s in sites if not _is_anchor(s.role)]

    # Build adjacency filtered to anchor-provider kinds
    anchor_neighbors: Dict[int, List[int]] = {a: [] for a in anchors}
    for (u, v, k) in edges:
        su, sv = sites[u], sites[v]
        if _is_anchor(su.role) and not _is_anchor(sv.role):
            anchor_neighbors[u].append(v)
        elif _is_anchor(sv.role) and not _is_anchor(su.role):
            anchor_neighbors[v].append(u)

    pairs: List[Tuple[Tuple[int, int], Tuple[int, int]]] = []

    # Helper: squared Euclidean distance
    def d2(ax: int, az: int, bx: int, bz: int) -> int:
        dx, dz = ax - bx, az - bz
        return dx * dx + dz * dz

    # Pre-list of anchor coords
    anchor_coords = [(sites[a].xz[0], sites[a].xz[1], a) for a in anchors]

    for p in providers:
        px, pz = p.xz
        best_anchor_idx = None
        best_cost = None

        # Prefer anchors that are already linked via an edge
        cand_anchors = []
        for a in anchors:
            if p.idx in anchor_neighbors.get(a, ()):
                cand_anchors.append(a)

        if not cand_anchors:
            # Fallback: nearest anchor by distance
            for (ax, az, aidx) in anchor_coords:
                cost = d2(px, pz, ax, az)
                if (best_cost is None) or (cost < best_cost):
                    best_cost = cost
                    best_anchor_idx = aidx
        else:
            for a in cand_anchors:
                ax, az = sites[a].xz
                cost = d2(px, pz, ax, az)
                if (best_cost is None) or (cost < best_cost):
                    best_cost = cost
                    best_anchor_idx = a

        if best_anchor_idx is not None:
            ax, az = sites[best_anchor_idx].xz
            pairs.append(((px, pz), (ax, az)))

    return pairs


def _build_overlays(plan: Any, env: _EnvShim, cfg: Dict[str, Any]) -> Dict[str, Any]:
    """
    Build a renderer-agnostic overlay description and attach to plan.
    Renderers that support it can read plan._viz_overlays; others can ignore it.
    """
    H, W = env.H, env.W
    sites = getattr(plan, "sites", []) or []

    # Counters
    anchors = [s for s in sites if _is_anchor(s.role)]
    providers = [s for s in sites if not _is_anchor(s.role)]
    nA = len(anchors)
    nP = len(providers)
    ratio = (nP / nA) if nA > 0 else 0.0
    cap = _capacity_estimate(H, W, cfg)

    # Provider→anchor thin lines
    pairs = _collect_provider_anchor_pairs(plan)

    # Soft ring radius
    ring_r = int(cfg.get("ANCHOR_SOFT_R", 0) or 0)

    # Circles center coords in raster space
    circles = []
    if ring_r > 0:
        for a in anchors:
            i, j = env.xz_to_ij(a.xz[0], a.xz[1])
            circles.append({"ij": (int(i), int(j)), "r": ring_r})

    hud = f"anchors={nA} providers={nP} p/a={ratio:.2f}" + (
        f" capacity={cap}" if cap is not None else ""
    )

    # Lines in raster (i,j) so renderers can draw without reprojecting
    lines = []
    for (p_xz, a_xz) in pairs:
        pi, pj = env.xz_to_ij(p_xz[0], p_xz[1])
        ai, aj = env.xz_to_ij(a_xz[0], a_xz[1])
        lines.append({"ij0": (int(pi), int(pj)), "ij1": (int(ai), int(aj))})

    return {
        "provider_anchor_lines": {
            "lines_ij": lines,
            "style": {"width": 1, "alpha": 0.35},  # thin, light
        },
        "anchor_soft_rings": {
            "circles_ij": circles,
            "style": {"width": 1, "alpha": 0.5},
        },
        "hud": {
            "text": hud,
        },
    }


# ----------------------------- main API -----------------------------

def write_all(
    plan: Any,
    tm: Any,
    outdir: str,
    cfg: Dict[str, Any],
    *,
    render_png_flag: bool = True,          # kept for back-compat; now means "render image"
    show_influence: bool = True,
    save_npz_flag: bool = False,
    png_name: str = "planner_map.ppm",     # default to PPM
    json_name: str = "plan.json",
    summary_name: str = "plan_summary.json",
    npz_name: str = "terrain_map.npz",
    background: str = "auto",
    fields: Optional[Any] = None,
) -> None:
    os.makedirs(outdir, exist_ok=True)

    # 1) Full JSON (as before, with flows if present)
    save_plan_json(plan, os.path.join(outdir, json_name))

    # 1b) Compact summary JSON (new, small enough to paste into chat)
    try:
        save_plan_summary(plan, os.path.join(outdir, summary_name))
    except Exception:
        # Never let summary export break the main pipeline
        pass

    # 2) Image (PPM) if requested
    if render_png_flag:
        # Lazy import; renderer is pure-stdlib and writes PPM
        from ..viz.render import render as render_ppm

        bounds = getattr(plan, "bounds", None) or {}
        env = _EnvShim(tm, bounds)

        # Rehydrate signals if the plan carried them
        if hasattr(plan, "_signals"):
            env.signals = plan._signals  # type: ignore[attr-defined]

        # ---- Build and attach overlays (renderer may consume or ignore) ----
        try:
            overlays = _build_overlays(plan, env, cfg)
        except Exception:
            overlays = {}
        try:
            # attach for renderer consumption without changing signature
            setattr(plan, "_viz_overlays", overlays)
        except Exception:
            pass

        render_ppm(
            plan,
            env,
            os.path.join(outdir, png_name),
            show_influence=bool(show_influence),
            background=background,
            fields=fields,
        )

    # 3) NPZ (if requested)
    if save_npz_flag:
        saver = getattr(tm, "save", None)
        if callable(saver):
            tm.save(os.path.join(outdir, npz_name))
