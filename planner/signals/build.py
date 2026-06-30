# planner/features/build.py
from __future__ import annotations
import numpy as np
from dataclasses import dataclass
from typing import Any, Optional, Tuple

from ..utils.utils import safe01  
from .kernels import box_blur   

def boundary_mask(shape: tuple[int, int], m: int) -> np.ndarray:
    H, W = shape
    M = max(0, int(m))
    mask = np.ones((H, W), dtype=bool)
    if M > 0:
        mask[:M, :] = False; mask[-M:, :] = False
        mask[:, :M] = False; mask[:, -M:] = False
    return mask

@dataclass
class Signals:
    height: np.ndarray              # float32 (blocks; for reference)
    elev_norm: np.ndarray           # float32 [0,1]
    slope: np.ndarray               # float32 [0,1]
    steep_mask: np.ndarray          # bool
    water_mask: np.ndarray          # bool
    shore_mask: np.ndarray          # bool
    fertility: np.ndarray           # float32 [0,1]

    open_mask: np.ndarray           # bool
    open_zone: np.ndarray           # float32 [0,1] (thresholded by tau_open)
    open_zone_raw: np.ndarray       # float32 [0,1] (ungated, blurred buildable score)
    flatness: np.ndarray            # float32 [0,1]
    height_pct: np.ndarray          # float32 [0,1] (== elev_norm)
    valley_bonus: np.ndarray        # float32 [0,1]
    water_ring_pref: np.ndarray     # float32 [0,1]
    fertility_smooth: np.ndarray    # float32 [0,1]

    tree_density: Optional[np.ndarray] = None   # float32 [0,1]
    ore_density: Optional[np.ndarray] = None    # float32 [0,1]

    rel_height_z: Optional[np.ndarray] = None   # float32 (relative height along Z)
    mountain_mask: Optional[np.ndarray] = None  # bool
    valley_mask: Optional[np.ndarray] = None    # bool (raw, before any blur)

    water_body_id: Optional[np.ndarray] = None  # int32
    water_type: Optional[np.ndarray] = None     # uint8
    shore_type: Optional[np.ndarray] = None     # uint8
    water_depth: Optional[np.ndarray] = None    # int16
    water_depth_norm: Optional[np.ndarray] = None  # float32 [0,1]
    water_dist: Optional[np.ndarray] = None     # float32 or other distance units

    tree_mask: Optional[np.ndarray] = None      # bool
    forest_id: Optional[np.ndarray] = None      # int32

    ore_mask: Optional[np.ndarray] = None       # bool
    ore_count: Optional[np.ndarray] = None      # int16

    rock_mask: Optional[np.ndarray] = None      # bool
    rock_density: Optional[np.ndarray] = None   # float32 [0,1]

    moisture: Optional[np.ndarray] = None       # float32 [0,1]

    biome_id: Optional[np.ndarray] = None       # int32
    biome_simplified: Optional[np.ndarray] = None  # int16


def _local_variance01(height: np.ndarray, r: int = 3) -> np.ndarray:
    h = height.astype(np.float32, copy=False)
    m   = box_blur(h,   r)
    msq = box_blur(h*h, r)
    var = np.maximum(msq - m*m, 0.0)
    p95 = float(np.nanpercentile(var, 95.0))
    den = p95 if p95 > 1e-9 else (var.max() + 1e-9)
    return np.clip(var / den, 0.0, 1.0)

def _compute_open_zone(
    steep_mask: np.ndarray,
    water_mask: np.ndarray,
    r_open: int
) -> tuple[np.ndarray, np.ndarray]:
    buildable = (~steep_mask) & (~water_mask)
    base = buildable.astype(np.float32)
    blurred = box_blur(base, max(int(r_open), 1))  # radius in cells
    open_zone_raw = safe01(blurred)
    return buildable, open_zone_raw

def _water_ring_pref(
    water_dist: Optional[np.ndarray],
    shore_mask: np.ndarray,
    near_blocks: float,
    far_blocks: float,
    shore_penalty: float,
) -> np.ndarray:
    H, W = shore_mask.shape
    if isinstance(water_dist, np.ndarray):
        d = water_dist.astype(np.float32, copy=False)
    else:
        d = np.zeros(shore_mask.shape, dtype=np.float32)

    dmax = float(d.max()) if d.size else 0.0
    is_normalized = dmax <= 1.001  # terrain.water makes it 0..1

    lo, hi = float(near_blocks), float(far_blocks)

    if is_normalized:
        if lo > 1.0 or hi > 1.0:
            est_diam = max(1.0, float((H - 1) + (W - 1)))  # cityblock diameter upper bound
            lo = np.clip(lo / est_diam, 0.0, 1.0)
            hi = np.clip(hi / est_diam, 0.0, 1.0)
    # else: raw distances, use lo/hi as-is

    if hi <= lo:
        hi = lo + 1e-6

    mid = 0.5 * (lo + hi)
    rise = np.clip((d - lo) / max(mid - lo, 1e-6), 0.0, 1.0)
    fall = np.clip((hi - d) / max(hi - mid, 1e-6), 0.0, 1.0)
    ring = np.minimum(rise, fall)

    penalty = shore_mask.astype(np.float32) * float(max(shore_penalty, 0.0))
    out = np.clip(ring - penalty, 0.0, 1.0)
    return out

def _opt_layer(
    L: dict,
    key: str,
    *,
    cast: Optional[np.dtype] = None,
    as_bool: bool = False,
    normalize: bool = False,
) -> Optional[np.ndarray]:
    arr = L.get(key)
    if not isinstance(arr, np.ndarray):
        return None
    if as_bool:
        return arr.astype(bool, copy=False)
    if normalize:
        return safe01(arr.astype(np.float32, copy=False))
    if cast is not None:
        return arr.astype(cast, copy=False)
    return arr

def build_signals(
    tm: Any,
    *,
    r_open: int,
    tau_open: float,
    water_ring_cfg: dict
) -> Signals:
    L = tm.layers if hasattr(tm, "layers") else tm

    # --- Required cores ---
    height = L["height"].astype(np.float32, copy=False)  # blocks

    elev_norm = L.get("elev_norm")
    if isinstance(elev_norm, np.ndarray):
        elev_norm = safe01(elev_norm.astype(np.float32, copy=False))
    else:
        hmin, hmax = float(height.min()), float(height.max())
        if hmax <= hmin:
            elev_norm = np.zeros_like(height, dtype=np.float32)
        else:
            elev_norm = ((height - hmin) / (hmax - hmin)).astype(np.float32)

    slope      = safe01(L["slope"])
    steep_mask = L["steep_mask"].astype(bool, copy=False)
    water_mask = L["water_mask"].astype(bool, copy=False)
    shore_mask = L["shore_mask"].astype(bool, copy=False)
    fertility  = safe01(L["fertility"])

    open_mask, open_zone_raw = _compute_open_zone(steep_mask, water_mask, r_open)

    flat_layer = L.get("flatness")
    if isinstance(flat_layer, np.ndarray):
        flatness = safe01(flat_layer.astype(np.float32, copy=False))
    else:
        var01 = _local_variance01(height, r=3)
        flatness = safe01(1.0 - var01)

    height_pct = elev_norm

    valley_mask = _opt_layer(L, "valley_mask", as_bool=True)

    if valley_mask is not None:
        valley_bonus = safe01(box_blur(valley_mask.astype(np.float32, copy=False), 5))
    else:
        valley_bonus = safe01((1.0 - height_pct) * (1.0 - slope))
        valley_bonus = safe01(box_blur(valley_bonus, 5))

    near = float(water_ring_cfg.get("near", 10))
    far  = float(water_ring_cfg.get("far", 45))
    shore_pen = float(water_ring_cfg.get("shore_penalty", 0.15))

    near_frac = water_ring_cfg.get("near_frac", None)
    far_frac  = water_ring_cfg.get("far_frac",  None)

    water_dist_arr = _opt_layer(L, "water_dist", cast=np.float32)
    if isinstance(near_frac, (int, float)) and isinstance(far_frac, (int, float)):
        near_use = float(near_frac)
        far_use  = float(far_frac)
        water_ring_pref = _water_ring_pref(water_dist_arr, shore_mask, near_use, far_use, shore_pen)
    else:
        water_ring_pref = _water_ring_pref(water_dist_arr, shore_mask, near, far, shore_pen)

    fertility_smooth = safe01(box_blur(fertility, 3))

    tree_density = _opt_layer(L, "tree_density", normalize=True)
    ore_density  = _opt_layer(L, "ore_density",  normalize=True)


    rel_height_z   = _opt_layer(L, "rel_height_z", cast=np.float32)
    mountain_mask  = _opt_layer(L, "mountain_mask", as_bool=True)

    water_body_id  = _opt_layer(L, "water_body_id", cast=np.int32)
    water_type     = _opt_layer(L, "water_type", cast=np.uint8)
    shore_type     = _opt_layer(L, "shore_type", cast=np.uint8)
    water_depth    = _opt_layer(L, "water_depth", cast=np.int16)
    water_depth_n  = _opt_layer(L, "water_depth_norm", normalize=True)

    tree_mask      = _opt_layer(L, "tree_mask", as_bool=True)
    forest_id      = _opt_layer(L, "forest_id", cast=np.int32)

    ore_mask       = _opt_layer(L, "ore_mask", as_bool=True)
    ore_count      = _opt_layer(L, "ore_count", cast=np.int16)

    rock_mask      = _opt_layer(L, "rock_mask", as_bool=True)
    rock_density   = _opt_layer(L, "rock_density", normalize=True)

    moisture       = _opt_layer(L, "moisture", normalize=True)

    biome_id       = _opt_layer(L, "biome_id", cast=np.int32)
    biome_simple   = _opt_layer(L, "biome_simplified", cast=np.int16)

    open_zone = np.where(
        open_zone_raw >= float(tau_open),
        open_zone_raw,
        0.0
    ).astype(np.float32)

    return Signals(
        height=height,
        elev_norm=elev_norm,
        slope=slope,
        steep_mask=steep_mask,
        water_mask=water_mask,
        shore_mask=shore_mask,
        fertility=fertility,
        open_mask=open_mask,
        open_zone=open_zone,           
        open_zone_raw=open_zone_raw,  
        flatness=flatness,
        height_pct=height_pct,
        valley_bonus=valley_bonus,
        water_ring_pref=water_ring_pref,
        fertility_smooth=fertility_smooth,
        tree_density=tree_density,
        ore_density=ore_density,
        rel_height_z=rel_height_z,
        mountain_mask=mountain_mask,
        valley_mask=valley_mask,
        water_body_id=water_body_id,
        water_type=water_type,
        shore_type=shore_type,
        water_depth=water_depth,
        water_depth_norm=water_depth_n,
        water_dist=water_dist_arr,
        tree_mask=tree_mask,
        forest_id=forest_id,
        ore_mask=ore_mask,
        ore_count=ore_count,
        rock_mask=rock_mask,
        rock_density=rock_density,
        moisture=moisture,
        biome_id=biome_id,
        biome_simplified=biome_simple,
    )
