from __future__ import annotations

FLATNESS_PCTL        = 95.0    # percentile used to normalize local variance
MIN_PROM_REGION      = 80      # minimum region size for prominence masks (cells)
MIN_STEEP_REGION     = 35      # minimum steep region size (cells)
MOUNTAIN_Z           = 1.15    # relative height z-score threshold
MOUNTAIN_MIN_HEIGHT  = 90.0    # absolute height lower bound for mountains (blocks)
VALLEY_Z             = -0.85   # relative height z-score threshold for valleys
VALLEY_MAX_SLOPE_DEG = 35.0    # slope cap (deg) used in valley logic

# ---------------- Shared vocab (scanner/features agree) --------------
ORE_TOKENS = (
    "coal", "iron", "copper", "gold", "redstone", "lapis", "diamond", "emerald",
    "nether_quartz", "ancient_debris",
)

ROCK_BASENAMES = (
    "stone", "deepslate", "tuff", "granite", "diorite", "andesite",
    "blackstone", "basalt", "calcite",
)
