from __future__ import annotations

# ---------------------------------------------------------------------------
# Region layout
# ---------------------------------------------------------------------------

# Approximate radius (in blocks) of the build region around each site.
REGION_RADIUS_DEFAULTS = {
    "hub":        28,
    "shelter":    22,
    "materials":  18,
    "sustenance": 18,
    "defense":    16,
    "trade":      18,
}

# Default roles that get a dedicated build region.
DEFAULT_ROLES_WITH_REGIONS = (
    "hub",
    "shelter",
    "materials",
    "sustenance",
    "defense",
    "trade",
)

# ---------------------------------------------------------------------------
# Local road grid inside regions
# ---------------------------------------------------------------------------

ROAD_WIDTH_DEFAULT = 2
ROAD_SPACING_DEFAULT = 14
PLOT_SIZE_DEFAULT = 12
FOUNDATION_DEPTH = 5

# ---------------------------------------------------------------------------
# Pathfinding / connectors
# ---------------------------------------------------------------------------

MAX_PATH_ITERATIONS = 120_000
CONNECT_TORCH_STEP = 17

# --- Pathfinding cost tunables ---------------------------------------------

PATH_WATER_PENALTY = 4.0
PATH_SLOPE_PENALTY_SCALE = 6.0
PATH_STEEP_PENALTY = 10.0
PATH_BIG_STEP_HEIGHT = 1
PATH_BIG_STEP_PENALTY_SCALE = 4.0
PATH_ON_ROAD_DISCOUNT = 0.45
PATH_ADJACENT_ROAD_PENALTY = 6.0

# ---------------------------------------------------------------------------
# Block choices
# ---------------------------------------------------------------------------

ROAD_BLOCK = "cobblestone"
BRIDGE_BLOCK = "oak_planks"
FOUNDATION_TOP_BLOCK = "grass_block"
FOUNDATION_FILL_BLOCK = "dirt"
WATER_BLOCK = "water"
AIR_BLOCK = "air"
TORCH_BLOCK = "torch"

# ---------------------------------------------------------------------------
# Overland bridges / stairs (steep terrain connectors)
# ---------------------------------------------------------------------------

OVERLAND_BRIDGE_WIDTH = 3
OVERLAND_BRIDGE_DECK_BLOCK = "stone_bricks"
OVERLAND_BRIDGE_SUPPORT_BLOCK = "stone_bricks"
OVERLAND_BRIDGE_RAIL_BLOCK = "stone_brick_wall"

# ---------------------------------------------------------------------------
# Water bridges (connector-specific)
# ---------------------------------------------------------------------------

MAIN_BRIDGE_DECK_BLOCK = "stone_bricks"
MAIN_BRIDGE_SUPPORT_BLOCK = "stone_bricks"
MAIN_BRIDGE_WALL_BLOCK = "stone_bricks"
AUX_BRIDGE_DECK_BLOCK = "oak_planks"
AUX_BRIDGE_SUPPORT_BLOCK = "oak_log"
BRIDGE_ARCH_MIN_LEN = 7
BRIDGE_ARCH_MAX_RISE = 2

# ---------------------------------------------------------------------------
# Block mixes for different road "tiers"
# ---------------------------------------------------------------------------

MAIN_ROAD_MIX = {
    "gravel":      0.50,
    "cobblestone": 0.35,
    "andesite":    0.15,
}

AUX_ROAD_MIX = {
    "dirt_path":   0.60,
    "coarse_dirt": 0.25,
    "gravel":      0.15,
}

# ---------------------------------------------------------------------------
# Junction decoration
# ---------------------------------------------------------------------------

JUNCTION_MIN_DEGREE = 3
JUNCTION_MARKER_BLOCK = "oak_fence"
JUNCTION_SIGN_BLOCK = "oak_sign"

__all__ = [
    "REGION_RADIUS_DEFAULTS",
    "DEFAULT_ROLES_WITH_REGIONS",
    "ROAD_WIDTH_DEFAULT",
    "ROAD_SPACING_DEFAULT",
    "PLOT_SIZE_DEFAULT",
    "FOUNDATION_DEPTH",
    "MAX_PATH_ITERATIONS",
    "CONNECT_TORCH_STEP",
    "PATH_WATER_PENALTY",
    "PATH_SLOPE_PENALTY_SCALE",
    "PATH_STEEP_PENALTY",
    "PATH_BIG_STEP_HEIGHT",
    "PATH_BIG_STEP_PENALTY_SCALE",
    "PATH_ON_ROAD_DISCOUNT",
    "PATH_ADJACENT_ROAD_PENALTY",
    "ROAD_BLOCK",
    "BRIDGE_BLOCK",
    "FOUNDATION_TOP_BLOCK",
    "FOUNDATION_FILL_BLOCK",
    "WATER_BLOCK",
    "AIR_BLOCK",
    "TORCH_BLOCK",
    "OVERLAND_BRIDGE_WIDTH",
    "OVERLAND_BRIDGE_DECK_BLOCK",
    "OVERLAND_BRIDGE_SUPPORT_BLOCK",
    "OVERLAND_BRIDGE_RAIL_BLOCK",
    "MAIN_BRIDGE_DECK_BLOCK",
    "MAIN_BRIDGE_SUPPORT_BLOCK",
    "MAIN_BRIDGE_WALL_BLOCK",
    "AUX_BRIDGE_DECK_BLOCK",
    "AUX_BRIDGE_SUPPORT_BLOCK",
    "BRIDGE_ARCH_MIN_LEN",
    "BRIDGE_ARCH_MAX_RISE",
    "MAIN_ROAD_MIX",
    "AUX_ROAD_MIX",
    "JUNCTION_MIN_DEGREE",
    "JUNCTION_MARKER_BLOCK",
    "JUNCTION_SIGN_BLOCK",
]
