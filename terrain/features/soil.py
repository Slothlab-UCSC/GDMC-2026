from __future__ import annotations

from typing import Dict, Any, Optional
import numpy as np

from ..utils.filters import box_blur_reflect, auto_kernel_size

FERTILE_BASENAMES = {
    "grass_block",
    "dirt",
    "podzol",
    "coarse_dirt",
    "mud",
    "farmland",
    "mycelium",
    "rooted_dirt",
    "moss_block",
}

# Surface materials explicitly infertile
INFERTILE_KEYWORDS = ("snow", "ice", "sand")


def _as_str_grid(a: np.ndarray) -> np.ndarray:
    a = np.asarray(a)
    if a.dtype.kind not in ("U", "S"):
        a = a.astype(str, copy=False)
    # normalize common sentinel spellings
    a = np.where((a == "None") | (a == "nan") | (a == "NaN"), "", a)
    return a


def build(
    H: np.ndarray,
    surface_blocks: np.ndarray,
    water_pkg: Optional[Dict[str, Any]],
    cfg: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Compute soil fertility and moisture using the precomputed surface block map.
    """
    # ---- shape checks / coercions ----
    H = np.asarray(H)
    assert H.ndim == 2, "H must be 2D"
    HH, WW = H.shape

    sb = _as_str_grid(surface_blocks)
    assert sb.shape == (HH, WW), "surface_blocks must match HxW"

    # ---- raw fertility mask (vectorized contains tests) ----
    fertile_mask = np.zeros((HH, WW), dtype=bool)
    for name in FERTILE_BASENAMES:
        # substring is OK (base_names are exact strings like "grass_block")
        fertile_mask |= (np.char.find(sb, name) >= 0)

    # knock out infertile surfaces (e.g., snow/ice/sand coverings)
    for bad in INFERTILE_KEYWORDS:
        fertile_mask &= (np.char.find(sb, bad) < 0)

    fertility_raw = fertile_mask.astype(np.float32, copy=False)

    # ---- smoothing via box blur ----
    # Read from cfg, fall back to legacy alias, then to a sensible default (5)
    k_cfg = int(cfg.get("soil_fertility_kernel", cfg.get("fertility_kernel", 5)))
    k = auto_kernel_size(k_cfg, minimum=1)
    fertility = box_blur_reflect(fertility_raw, k)

    # ---- optional moisture from water distance ----
    moisture_weight = float(cfg.get("moisture_weight", 0.30))
    moisture_weight = float(np.clip(moisture_weight, 0.0, 1.0))

    water_dist = None
    if water_pkg and isinstance(water_pkg, dict):
        layers = water_pkg.get("layers", {})
        wd = layers.get("water_dist", None)
        if wd is not None:
            wd = np.asarray(wd, dtype=np.float32)
            if wd.shape == (HH, WW):
                water_dist = wd

    # moisture = inverse distance if available, else zeros
    if water_dist is not None:
        moisture = 1.0 - water_dist
        np.clip(moisture, 0.0, 1.0, out=moisture)

        # blend proximity into fertility gently (maintain [0,1])
        fertility = (1.0 - moisture_weight) * fertility + moisture_weight * moisture
        np.clip(fertility, 0.0, 1.0, out=fertility)
    else:
        moisture = np.zeros_like(fertility, dtype=np.float32)

    return {
        "layers": {
            "fertility": fertility.astype(np.float32, copy=False),
            "moisture":  moisture.astype(np.float32, copy=False),
        },
        "extras": {
            "fertility_mask": fertile_mask,
            "kernel_used": int(k),
            "moisture_weight": float(moisture_weight),
        },
        "metadata": {},
    }
