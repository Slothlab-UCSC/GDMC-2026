from __future__ import annotations

from typing import Dict, Any, List, Tuple, Optional
import numpy as np

from ..utils.filters import box_blur_reflect, auto_kernel_size
from ..utils.gridops import label_components_4, prune_by_area, compact_labels

DEFAULT_TREE_KERNEL = 15
LARGE_SEL_SHAPE = (2048, 2048)     
DEFAULT_TREE_KERNEL_LARGE_CAP = 7  

def build(
    H: np.ndarray,
    hits: Dict[str, List[Tuple[int, int, int]]],
    cfg: Dict[str, Any],
    *,
    origin: Optional[Tuple[int, int]] = None,  
) -> Dict[str, Any]:
    """
    Compute vegetation-related layers:
    """
    # ---- shape checks ----
    H = np.asarray(H)
    assert H.ndim == 2, "H must be 2D"
    HH, WW = H.shape

    # ---- config ----
    kernel_req = int(cfg.get("tree_kernel", DEFAULT_TREE_KERNEL))
    dense_threshold = float(cfg.get("forest_dense_threshold", 0.25))
    min_forest_area = int(cfg.get("min_forest_area", 80))

    # Vegetation-specific guard: avoid oversmoothing and heavy cost on very large selections
    cap_shape = tuple(cfg.get("tree_kernel_cap_shape", LARGE_SEL_SHAPE))
    large_cap = int(cfg.get("tree_kernel_large_cap", DEFAULT_TREE_KERNEL_LARGE_CAP))
    if HH >= cap_shape[0] and WW >= cap_shape[1] and kernel_req > large_cap:
        kernel_req = large_cap

    # Make final kernel odd and >=1 (no shape-based logic inside filters)
    k = auto_kernel_size(kernel_req, minimum=1)

    # ---- world→local origin ----
    if origin is None:
        origin = cfg.get("scan_origin") or cfg.get("origin")
    xmin, zmin = origin if origin is not None else (0, 0)

    # Local helper for canonical mapping; mirrors TerrainMap._ij semantics.
    def _ij(x: int, z: int) -> Tuple[int, int]:
        return (z - zmin), (x - xmin)

    # ---------------- Tree presence mask ----------------
    tree_mask = np.zeros((HH, WW), dtype=bool)
    for (x, _y, z) in hits.get("trees", []) or []:
        i, j = _ij(x, z)
        if 0 <= i < HH and 0 <= j < WW:
            tree_mask[i, j] = True

    # ---------------- Density map via box blur ----------------
    tree_density = box_blur_reflect(tree_mask.astype(np.float32), k)

    # Normalize to [0,1] (robust to small numerical drift)
    dmin, dmax = float(tree_density.min()), float(tree_density.max())
    if dmax > dmin:
        tree_density = (tree_density - dmin) / (dmax - dmin)
    np.clip(tree_density, 0.0, 1.0, out=tree_density)

    # ---------------- Forest detection ----------------
    dense = tree_density >= dense_threshold

    # If the map has very low variation, fall back to a percentile threshold
    if np.ptp(tree_density) < 0.1:
        # 75th percentile tends to isolate the denser clumps on flat distributions
        pctl = float(np.percentile(tree_density, 75))
        dense = tree_density >= pctl

    # Prune small dense regions using shared helper (returns boolean when input is boolean)
    dense = prune_by_area(dense, min_forest_area)

    # Label and then compact to 0..K-1 component IDs
    forest_id = label_components_4(dense)   # -1 = background
    forest_id = compact_labels(forest_id)   # make IDs contiguous

    return {
        "layers": {
            "tree_mask": tree_mask,
            "tree_density": tree_density.astype(np.float32, copy=False),
            "forest_id": forest_id.astype(np.int32, copy=False),
        },
        "extras": {
            "tree_kernel_used": int(k),
            "tree_kernel_large_cap": int(large_cap),
            "tree_kernel_cap_shape": tuple(int(x) for x in cap_shape),
        },
        "metadata": {},
    }
