from __future__ import annotations
from typing import Any, Dict, Tuple
from ..utils.constants import (
    REGION_RADIUS_DEFAULTS,
    DEFAULT_ROLES_WITH_REGIONS,
    ROAD_WIDTH_DEFAULT,
    ROAD_SPACING_DEFAULT,
    PLOT_SIZE_DEFAULT,
)

operation_options: Dict[str, Tuple[str, Any]] = {
    # High-level feature toggles
    "build_local_roads":   ("bool", True),
    "build_structures":    ("bool", True),
    "connect_edges":       ("bool", True),

    # Global RNG seed for generator (0 = arbitrary default, but deterministic)
    # This controls e.g. connector road variation. Other modules can also
    # read cfg["seed"] if they need reproducible randomness.
    "seed": ("int", 0),

    # Which planner roles get build regions at all
    "roles_with_regions":    ("str", ",".join(DEFAULT_ROLES_WITH_REGIONS)),
    "region_radius_hub":     ("int", REGION_RADIUS_DEFAULTS["hub"]),
    "region_radius_shelter": ("int", REGION_RADIUS_DEFAULTS["shelter"]),

    # Base local road / grid parameters (used by roads.build_local_roads)
    "road_width":   ("int", ROAD_WIDTH_DEFAULT),
    "road_spacing": ("int", ROAD_SPACING_DEFAULT),
    "plot_size":    ("int", PLOT_SIZE_DEFAULT),

    # Hub-specific overrides for the 3×3 central grid
    # (fall back to the base local road parameters if not set)
    "hub_road_width": ("int", ROAD_WIDTH_DEFAULT),
    "hub_plot_size":  ("int", 14),

    # Connector-specific width (falls back to road_width in the normalizer)
    "connector_width": ("int", 3),
}


def normalize_generator_cfg(options: Dict[str, Any] | None) -> Dict[str, Any]:
    """Normalize user-facing generator options into an internal cfg dict.

    This is the single place that should define:
      * which keys exist
      * their types / defaults
      * how they map onto the generator behavior

    Anything that other modules read from ctx.cfg should be set here.
    """
    opt = options or {}
    cfg: Dict[str, Any] = {}

    # Feature flags ---------------------------------------------------------
    cfg["build_local_roads"] = bool(opt.get("build_local_roads", True))
    cfg["build_structures"]  = bool(opt.get("build_structures", True))
    cfg["connect_edges"]     = bool(opt.get("connect_edges", True))

    # Global RNG seed -------------------------------------------------------
    # Keep it simple: always store an int, default 0.
    cfg["seed"] = int(opt.get("seed", 0))

    # Roles / region radii --------------------------------------------------
    roles_val = opt.get("roles_with_regions", ",".join(DEFAULT_ROLES_WITH_REGIONS))
    if isinstance(roles_val, str):
        cfg["roles_with_regions"] = [r.strip() for r in roles_val.split(",") if r.strip()]
    elif isinstance(roles_val, (list, tuple)):
        cfg["roles_with_regions"] = [str(r).strip() for r in roles_val if str(r).strip()]
    else:
        cfg["roles_with_regions"] = list(DEFAULT_ROLES_WITH_REGIONS)

    cfg["region_radius_hub"] = int(
        opt.get("region_radius_hub", REGION_RADIUS_DEFAULTS["hub"])
    )
    cfg["region_radius_shelter"] = int(
        opt.get("region_radius_shelter", REGION_RADIUS_DEFAULTS["shelter"])
    )
    # Fallback radius for any role not explicitly in REGION_RADIUS_DEFAULTS
    cfg["region_radius_default"] = int(opt.get("region_radius_default", 18))

    # Local roads / grids ---------------------------------------------------
    # These are the parameters that roads.build_local_roads() actually uses.
    cfg["road_width"] = int(opt.get("road_width", ROAD_WIDTH_DEFAULT))
    cfg["road_spacing"] = int(opt.get("road_spacing", ROAD_SPACING_DEFAULT))
    cfg["plot_size"] = int(opt.get("plot_size", PLOT_SIZE_DEFAULT))

    # Hub-specific overrides fall back to the base local-road params
    cfg["hub_road_width"] = int(opt.get("hub_road_width", cfg["road_width"]))
    cfg["hub_plot_size"] = int(opt.get("hub_plot_size", 14))

    # Connector width falls back to whatever road_width we ended up with
    cfg["connector_width"] = int(opt.get("connector_width", cfg["road_width"]))

    # Nested configs passthrough -------------------------------------------
    if "terrain" in opt:
        cfg["terrain"] = opt["terrain"]
    if "planner" in opt:
        cfg["planner"] = opt["planner"]

    return cfg
