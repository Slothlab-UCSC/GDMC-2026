from __future__ import annotations
from typing import Dict, Any

"""
User-tunable defaults and normalization.
"""
# ---------------------------------------------------------------------
# UI → internal mapping (kept for compatibility with older UI labels)
# ---------------------------------------------------------------------
_UI_TO_INTERNAL = {
    "Save NPZ": ("save_npz", True),
    "Export Quick PPMs": ("export_quick_ppms", False),
    "Generate Visuals": ("generate_visuals", True),

    # Water
    "Water: Depth Scan": ("include_depth_scan", False),
    "Water: Depth Limit": ("water_depth_limit", 12),
    "Water: Min Lake Area": ("water_min_lake_area", 80),

    # Vegetation / Forests
    "Trees: Kernel": ("tree_kernel", 9),
    "Forest: Dense Threshold": ("forest_dense_threshold", 0.5),
    "Forest: Min Area": ("min_forest_area", 80),

    # Ores / Soil
    "Ore: Scan Depth": ("ore_scan_depth", 8),
    "Ore: Rock Kernel": ("rock_density_kernel", 9),
    "Ore: Denoise Min Neighbors": ("ore_noise_min_neighbors", 3),
    "Soil: Fertility Kernel": ("soil_fertility_kernel", 5),

    # Topography (newly exposed)
    "Topo: Steep Slope Cutoff (deg)": ("steep_slope_deg_cutoff", 45.0),
    "Topo: Flatness Kernel": ("flatness_kernel", 25),
    "Topo: Prominence Window": ("prominence_window", 65),
}

# ---------------------------------------------------------------------
# Default values for internal configuration (user-tunable)
# ---------------------------------------------------------------------
DEFAULTS = {
    "save_npz": True,
    "export_quick_ppms": False,
    "generate_visuals": True,

    # Water
    "include_depth_scan": False,
    "water_depth_limit": 12,
    "water_min_lake_area": 80,

    # Vegetation / Forests
    "tree_kernel": 9,
    "forest_dense_threshold": 0.5,
    "min_forest_area": 80,

    # Ores / Soil
    "ore_scan_depth": 8,
    "rock_density_kernel": 9,
    "ore_noise_min_neighbors": 3,
    "soil_fertility_kernel": 5,

    # Topography (moved here from constants)
    "steep_slope_deg_cutoff": 45.0,  # deg
    "flatness_kernel": 25,           # odd window size preferred
    "prominence_window": 65,         # odd window size preferred
}

# ---------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------
def _pos_int(v: Any, *, minimum: int = 0) -> int:
    try:
        iv = int(v)
    except Exception:
        iv = minimum
    if iv < minimum:
        iv = minimum
    return iv

def _pos_float(v: Any, *, minimum: float = 0.0) -> float:
    try:
        fv = float(v)
    except Exception:
        fv = minimum
    if fv < minimum:
        fv = minimum
    return fv

def normalize_options(opt_in: Dict[str, Any] | None) -> Dict[str, Any]:
    """Merge UI options and internal defaults into a consistent cfg dict."""
    opt_in = dict(opt_in or {})
    out = dict(DEFAULTS)

    # direct internal keys override defaults
    for k in list(DEFAULTS):
        if k in opt_in and opt_in[k] is not None:
            out[k] = opt_in[k]

    # UI labels override defaults too
    for label, (key, _default) in _UI_TO_INTERNAL.items():
        if label in opt_in and opt_in[label] is not None:
            out[key] = opt_in[label]

    # booleans
    for b in ("save_npz", "export_quick_ppms", "generate_visuals", "include_depth_scan"):
        out[b] = bool(out[b])

    # positive ints
    for i in (
        "water_depth_limit",
        "water_min_lake_area",
        "min_forest_area",
        "ore_scan_depth",
        "rock_density_kernel",
        "soil_fertility_kernel",
        "tree_kernel",
        "prominence_window",
        "flatness_kernel",
    ):
        out[i] = _pos_int(out[i], minimum=1)

    # non-negative ints
    out["ore_noise_min_neighbors"] = _pos_int(out["ore_noise_min_neighbors"], minimum=0)

    # floats / thresholds
    out["forest_dense_threshold"] = _pos_float(out.get("forest_dense_threshold", 0.5), minimum=0.0)
    if out["forest_dense_threshold"] > 1.0:
        out["forest_dense_threshold"] = 1.0

    # slope cutoff (deg)
    out["steep_slope_deg_cutoff"] = _pos_float(out.get("steep_slope_deg_cutoff", 45.0), minimum=0.0)

    # Ensure odd kernel sizes where appropriate (gentle normalization)
    for k in ("tree_kernel", "soil_fertility_kernel", "rock_density_kernel",
              "flatness_kernel", "prominence_window"):
        if out[k] % 2 == 0:  # make odd by bumping up
            out[k] += 1

    # Back-compat aliases so older calls still work
    out.setdefault("min_lake_area", out["water_min_lake_area"])
    out.setdefault("fertility_kernel", out["soil_fertility_kernel"])

    return out
