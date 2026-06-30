# planner/features/theme.py
from __future__ import annotations

from typing import Any, Optional
import numpy as np


def _get_layer(env: Any, name: str) -> Optional[np.ndarray]:
    sig = getattr(env, "signals", None)
    if sig is not None and hasattr(sig, name):
        arr = getattr(sig, name)
        if isinstance(arr, np.ndarray):
            return arr

    for attr in ("layers", "masks"):
        obj = getattr(env, attr, None)
        if isinstance(obj, dict) and name in obj and isinstance(obj[name], np.ndarray):
            return obj[name]

    if hasattr(env, name) and isinstance(getattr(env, name), np.ndarray):
        return getattr(env, name)

    terr = getattr(env, "terrain", None)
    if isinstance(terr, dict) and name in terr and isinstance(terr[name], np.ndarray):
        return terr[name]

    if hasattr(terr, "get"):
        try:
            arr = terr.get(name)
            if isinstance(arr, np.ndarray):
                return arr
        except Exception:
            pass

    return None


def _frac_true(arr: Optional[np.ndarray], thresh: Optional[float] = None) -> float:
    if arr is None:
        return 0.0
    if arr.dtype == np.bool_:
        return float(np.nanmean(arr.astype(np.float32)))
    if thresh is not None:
        return float(np.nanmean((arr >= thresh).astype(np.float32)))
    return float(np.nanmean((arr > 0).astype(np.float32)))


def _mean(arr: Optional[np.ndarray]) -> float:
    if arr is None:
        return 0.0
    return float(np.nanmean(arr.astype(np.float32)))


def infer_theme(env: Any) -> str:
    water_mask = _get_layer(env, "water_mask")
    shore_mask = _get_layer(env, "shore_mask")
    steep_mask = _get_layer(env, "steep_mask")
    mountain_mask = _get_layer(env, "mountain_mask")

    elev_norm = _get_layer(env, "elev_norm")
    slope = _get_layer(env, "slope")
    fertility = _get_layer(env, "fertility")
    moisture = _get_layer(env, "moisture")
    tree_density = _get_layer(env, "tree_density")

    # 1) Riverland: significant water footprint and shoreline presence
    water_frac = _frac_true(water_mask)
    shore_frac = _frac_true(shore_mask)
    if water_frac >= 0.08 and shore_frac >= 0.03:
        return "riverland"

    # 2) Highlands: steep/mountain/elevation dominates
    steep_frac = _frac_true(steep_mask)
    mtn_frac = _frac_true(mountain_mask)
    high_elev_frac = _frac_true(elev_norm, thresh=0.70)
    if (steep_frac + mtn_frac) >= 0.25 or high_elev_frac >= 0.40:
        return "highlands"

    # 3) Drylands: poor fertility and moisture
    fert_mean = _mean(fertility)  
    moist_mean = _mean(moisture)  
    if fert_mean <= 0.30 and moist_mean <= 0.30:
        return "drylands"

    # 4) Woodlands: abundant tree density
    tree_mean = _mean(tree_density)  
    if tree_mean >= 0.45:
        return "woodlands"

    # 5) Fallback
    return "temperate"
