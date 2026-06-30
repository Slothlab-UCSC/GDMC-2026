from __future__ import annotations
from typing import Dict, Any
import numpy as np

from ..utils.filters import box_blur_reflect, ensure_odd
from ..utils.gridops import remove_isolated

def build(
    *,
    H: np.ndarray,
    cfg: Dict[str, Any],
    ore_count: np.ndarray,
    rock_surface_mask: np.ndarray,
) -> Dict[str, Any]:
    """
    Build ore layers from the scanner.
    """
    H = np.asarray(H)
    oc = np.asarray(ore_count)
    rocks = np.asarray(rock_surface_mask, dtype=bool)

    # Basic shape sanity
    assert H.ndim == 2 and oc.ndim == 2 and rocks.ndim == 2, "Inputs must be 2D"
    assert H.shape == oc.shape == rocks.shape, "H, ore_count, rock_surface_mask must share shape"

    noise_min_neighbors = int(cfg.get("ore_noise_min_neighbors", 3))
    rock_kernel = ensure_odd(int(cfg.get("rock_density_kernel", 9)))

    # ore_mask & normalized ore_density
    ore_mask = oc > 0
    cmax = int(oc.max())
    if cmax > 0:
        ore_density = (oc.astype(np.float32) / float(cmax)).astype(np.float32)
    else:
        ore_density = np.zeros_like(oc, dtype=np.float32)

    # denoise ore speckles using shared util (4-neigh minimum)
    if noise_min_neighbors > 0:
        ore_mask = remove_isolated(ore_mask, min_neighbors=noise_min_neighbors)

    # rock density via shared box blur (input in [0,1] so output stays in [0,1])
    rock_density = box_blur_reflect(rocks.astype(np.float32), rock_kernel).astype(np.float32)

    return {
        "layers": {
            "ore_mask":     ore_mask.astype(bool, copy=False),
            "ore_count":    oc.astype(np.int16, copy=False),      # schema: int16
            "ore_density":  ore_density.astype(np.float32, copy=False),
            "rock_mask":    rocks.astype(bool, copy=False),
            "rock_density": rock_density.astype(np.float32, copy=False),
        },
        "extras": {},
        "metadata": {},
    }
