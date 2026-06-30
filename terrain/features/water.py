from __future__ import annotations

from typing import Dict, Any, List, Tuple, Optional
import numpy as np

from ..utils.gridops import (
    label_components_4,
    compact_labels,
    cityblock_distance,
    compute_shore_mask,
    remove_small_regions,
    binary_dilate_4,
)
from ..utils.helpers import get_block, is_water

# Water type codes (use int arrays + palette for memory efficiency)
WATER_TYPE_PALETTE = ["ocean", "river", "lake", "pond"]  # 0..3
OCEAN, RIVER, LAKE, POND = range(4)

# Shore type palette mirrors water types (+ "none" for non-shore cells)
SHORE_TYPE_PALETTE = ["none"] + WATER_TYPE_PALETTE  # 0=none, 1..4 mirror above
SHORE_NONE, SHORE_OCEAN, SHORE_RIVER, SHORE_LAKE, SHORE_POND = range(5)


def build(
    H: np.ndarray,
    hits: Dict[str, List[Tuple[int, int, int]]],
    biome_ids: Optional[np.ndarray],
    cfg: Dict[str, Any],
    *,
    origin: Optional[Tuple[int, int]] = None,       # (xmin, zmin) world→local
    biome_palette: Optional[List[str]] = None,      # id -> name (if biome_ids given)
    world=None,                                     # for optional depth scans
    dimension: str = "minecraft:overworld",
    game_version=None,
) -> Dict[str, Any]:
    """
    Build water-related layers from the heightmap + raw water column hits.
    """
    H = np.asarray(H)
    assert H.ndim == 2, "H must be 2D"
    HH, WW = H.shape

    # ---------------- origin ----------------
    if origin is None:
        origin = cfg.get("scan_origin") or cfg.get("origin")
    xmin, zmin = origin if origin is not None else (0, 0)

    # ---------------- raw water mask (keep everything) ---------------
    water_positions: List[Tuple[int, int, int]] = hits.get("water", []) or []
    water_mask = np.zeros((HH, WW), dtype=bool)

    for (x, _y, z) in water_positions:
        i, j = (z - zmin), (x - xmin)  # SOUTH-UP
        if 0 <= i < HH and 0 <= j < WW:
            water_mask[i, j] = True

    # ---------------- counting-only label mask -----------------------
    bridge_iters = int(cfg.get("water_count_bridge_iters", 1))
    min_comp     = int(cfg.get("water_count_min_component", 300))

    label_mask = water_mask.copy()
    if bridge_iters > 0:
        label_mask = binary_dilate_4(label_mask, bridge_iters)

    if min_comp > 0:
        label_mask = remove_small_regions(label_mask, min_comp)

    # ---------------- component labeling on label_mask ----------------
    water_body_id = label_components_4(label_mask)   # -1 for non-labeled (land or dropped)
    water_body_id = compact_labels(water_body_id)

    # areas & boundary-touching set for typing
    flat = water_body_id.ravel()
    valid = flat >= 0
    areas = np.bincount(flat[valid]) if valid.any() else np.array([], dtype=np.int64)

    boundary_ids: set[int] = set()
    if label_mask.any():
        for edge in (
            water_body_id[0, :],
            water_body_id[-1, :],
            water_body_id[:, 0],
            water_body_id[:, -1],
        ):
            boundary_ids.update(int(v) for v in np.unique(edge) if v >= 0)

    # ---------------- classification (on counted comps) ---------------
    min_lake_area = int(cfg.get("water_min_lake_area", 300))

    water_type_codes = np.full((HH, WW), 255, dtype=np.uint8)  
    comp_type: Dict[int, int] = {}

    biome_is_available = (biome_ids is not None) and (biome_palette is not None)
    if biome_is_available:
        name_by_gid = dict(enumerate(biome_palette))
        ocean_gids = {gid for gid, nm in name_by_gid.items() if "ocean" in nm}
        river_gids = {gid for gid, nm in name_by_gid.items() if "river" in nm}
    else:
        ocean_gids = river_gids = set()

    comp_ids = np.unique(water_body_id)
    comp_ids = comp_ids[comp_ids >= 0]

    for cid in comp_ids.tolist():
        area = int(areas[cid]) if cid < len(areas) else 0
        touches = cid in boundary_ids

        label: Optional[int] = None
        if biome_is_available and area > 0:
            coords = np.argwhere(water_body_id == cid)
            if coords.shape[0] > 4096:
                step = max(1, coords.shape[0] // 1024)
                coords = coords[::step]

            gids: set[int] = set()
            for (i, j) in coords:
                g = int(biome_ids[i, j])
                if g >= 0:
                    gids.add(g)

            if gids & ocean_gids:
                label = OCEAN
            elif gids & river_gids:
                label = RIVER if touches else LAKE

        if label is None:
            label = RIVER if touches else (LAKE if area >= min_lake_area else POND)

        comp_type[cid] = label

    w_i, w_j = np.where(water_mask)
    for i, j in zip(w_i.tolist(), w_j.tolist()):
        cid = int(water_body_id[i, j])
        if cid >= 0:
            water_type_codes[i, j] = np.uint8(comp_type.get(cid, POND))
        else:
            # not part of any counted component (e.g., tiny puddle)
            pass

    # ---------------- shore & distances (based on full mask) ----------
    shore_mask = compute_shore_mask(water_mask)
    shore_type_codes = np.zeros_like(water_type_codes, dtype=np.uint8)  # 0 = none

    if shore_mask.any():
        si, sj = np.where(shore_mask)
        for i, j in zip(si.tolist(), sj.tolist()):
            best_type = SHORE_NONE
            best_area = -1
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ni, nj = i + di, j + dj
                if 0 <= ni < HH and 0 <= nj < WW and water_mask[ni, nj]:
                    cid = int(water_body_id[ni, nj])
                    area = int(areas[cid]) if (cid >= 0 and cid < len(areas)) else 0
                    ctype = comp_type.get(cid, RIVER) if cid >= 0 else RIVER
                    if area > best_area:
                        best_area = area
                        best_type = 1 + int(ctype)  # 0..3 → 1..4
            shore_type_codes[i, j] = np.uint8(best_type)

    # ---------------- optional depth scan (output only) ---------------
    depth_limit = int(cfg.get("water_depth_limit", 12))
    water_depth = np.zeros_like(H, dtype=np.int16)
    if world is not None and depth_limit > 0 and len(water_positions) > 0:
        for (x, y_surface, z) in water_positions:
            i, j = (z - zmin), (x - xmin)  # SOUTH-UP
            if not (0 <= i < HH and 0 <= j < WW):
                continue
            depth = 0
            y = int(H[i, j]) - 1
            steps = 0
            while steps < depth_limit and y >= -64:
                blk = get_block(world, x, y, z, dimension, game_version)
                if blk is not None and is_water(blk):
                    depth += 1
                    y -= 1
                    steps += 1
                else:
                    break
            water_depth[i, j] = np.int16(depth)

    depth_den = max(1, depth_limit)
    water_depth_norm = np.clip(
        water_depth.astype(np.float32) / float(depth_den), 0.0, 1.0
    )

    # ---------------- distance-to-water (full mask) -------------------
    dist = cityblock_distance(water_mask)  # 0 on water cells
    dmax = float(dist.max()) if dist.size else 0.0
    water_dist = (dist / dmax).astype(np.float32) if dmax > 0 else dist.astype(np.float32)

    return {
        "layers": {
            "water_mask": water_mask,                                 
            "water_body_id": water_body_id.astype(np.int32, copy=False),
            "water_type": water_type_codes.astype(np.uint8, copy=False),
            "shore_mask": shore_mask,
            "shore_type": shore_type_codes.astype(np.uint8, copy=False),
            "water_depth": water_depth.astype(np.int16, copy=False),
            "water_depth_norm": water_depth_norm.astype(np.float32, copy=False),
            "water_dist": water_dist.astype(np.float32, copy=False),
        },
        "extras": {
            "water_type_palette": WATER_TYPE_PALETTE,
            "shore_type_palette": SHORE_TYPE_PALETTE,
        },
        "metadata": {},
    }
