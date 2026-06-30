from __future__ import annotations

from typing import Dict, Any, List, Optional
import numpy as np

from ..utils.gridops import fill_missing_by_nearest_4

SIMPLIFIED_CATEGORIES = (
    "plains", "forest", "mountain", "desert", "taiga",
    "snow", "jungle", "swamp", "ocean", "river", "shore",
)
SIMPLIFIED_INDEX = {name: i for i, name in enumerate(SIMPLIFIED_CATEGORIES)}
CORE_MASK_KEYS = ("forest", "desert", "snow", "ocean", "river")


def build(
    biome_ids: np.ndarray,
    cfg: Dict[str, Any],
    *,
    biome_palette: List[str],
    layers_for_stats: Optional[Dict[str, np.ndarray]] = None,
) -> Dict[str, Any]:
    """
    Assemble biome outputs from sampled ids + palette and (optionally) compute per-biome stats.
    """
    ids = np.asarray(biome_ids, dtype=np.int32)
    assert ids.ndim == 2, "biome_ids must be 2D"

    # 1) Fill missing (-1) via nearest-4 interpolation
    filled_ids = fill_missing_by_nearest_4(ids, missing_val=-1)

    # 2) Simplify names → category codes
    gid_to_code = {
        gid: SIMPLIFIED_INDEX.get(_simplify_biome_name(name), SIMPLIFIED_INDEX["plains"])
        for gid, name in enumerate(biome_palette)
    }

    default_code = np.int16(SIMPLIFIED_INDEX["plains"])
    flat = filled_ids.ravel()
    out_flat = np.empty_like(flat, dtype=np.int16)
    for gid in np.unique(flat):
        out_flat[flat == gid] = np.int16(gid_to_code.get(int(gid), int(default_code)))
    simp_codes = out_flat.reshape(filled_ids.shape)

    # 3) Core masks for convenience
    biome_masks: Dict[str, np.ndarray] = {
        key: (simp_codes == SIMPLIFIED_INDEX[key]) for key in CORE_MASK_KEYS
    }

    # 4) Optional per-biome stats
    per_biome_stats: Dict[str, Dict[str, float]] = {}
    if layers_for_stats:
        gids = np.unique(filled_ids)
        for gid in gids:
            if gid < 0:
                continue
            mask = (filled_ids == int(gid))
            cnt = int(mask.sum())
            if cnt == 0:
                continue
            bname = (
                biome_palette[int(gid)]
                if 0 <= int(gid) < len(biome_palette)
                else f"gid:{int(gid)}"
            )
            stats: Dict[str, float] = {}
            for lname, layer in layers_for_stats.items():
                arr = np.asarray(layer)
                if arr.shape != filled_ids.shape:
                    continue
                stats[lname] = float(arr[mask].mean()) if cnt > 0 else float("nan")
            per_biome_stats[bname] = stats

    return {
        "layers": {
            "biome_id": filled_ids.astype(np.int32, copy=False),
            "biome_simplified": simp_codes.astype(np.int16, copy=False),
        },
        "extras": {
            "biome_palette": list(biome_palette),
            "biome_simplified_palette": list(SIMPLIFIED_CATEGORIES),
            "biome_masks": biome_masks,
            "per_biome_stats": per_biome_stats,
        },
        "metadata": {},
    }

def _simplify_biome_name(name: str) -> str:
    n = (name or "").lower()
    n = n.replace("universal_minecraft:", "").replace("minecraft:", "")

    # Water first
    if "ocean" in n:
        return "ocean"
    if "river" in n:
        return "river"

    # Snow / Ice
    if any(k in n for k in ("frozen", "snowy", "ice", "grove")):
        return "snow"

    # Shoreline
    if "beach" in n or "shore" in n:
        return "shore"

    # Dry / Arid
    if any(k in n for k in ("desert", "badlands", "savanna")):
        return "desert"

    # Jungle
    if "jungle" in n or "bamboo_jungle" in n:
        return "jungle"

    # Swamp / Mangrove
    if "swamp" in n or "mangrove" in n:
        return "swamp"

    # Mountains / Peaks / High slopes (avoid windswept_hills)
    if "mountain" in n or (("windswept" in n and "hill" not in n)) or "peaks" in n or "meadow" in n:
        return "mountain"

    # Taiga / Coniferous
    if any(k in n for k in ("taiga", "spruce", "pine")):
        return "taiga"

    # Forests
    if any(k in n for k in (
        "forest", "birch", "dark_forest", "flower_forest",
        "cherry", "woodland", "cherry_grove", "pale_garden"
    )):
        return "forest"

    # Neutralize to plains
    if "mushroom" in n:
        return "plains"
    if any(k in n for k in ("deep_dark", "dripstone_caves", "lush_caves")):
        return "plains"
    if "hill" in n or "plateau" in n:
        return "plains"

    return "plains"
