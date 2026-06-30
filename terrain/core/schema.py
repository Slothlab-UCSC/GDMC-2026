from __future__ import annotations
import numpy as np

"""
TerrainMap schema and validation metadata.
"""

REQUIRED_CORE_LAYERS = (
    "height",        # int16
    "slope",         # float32 [0,1]
    "steep_mask",    # bool
    "water_mask",    # bool
    "shore_mask",    # bool
    "fertility",     # float32 [0,1]
    "biome_id",      # int32 (−1 allowed only where chunk biome missing)
)

DTYPE_SCHEMA = {
    # Topography
    "height": np.int16,
    "elev_norm": np.float32,
    "slope": np.float32,
    "steep_mask": np.bool_,
    "flatness": np.float32,
    "rel_height_z": np.float32,
    "mountain_mask": np.bool_,
    "valley_mask": np.bool_,

    # Water
    "water_mask": np.bool_,
    "water_body_id": np.int32,
    "water_type": np.uint8,
    "shore_mask": np.bool_,
    "shore_type": np.uint8,
    "water_depth": np.int16,
    "water_depth_norm": np.float32,
    "water_dist": np.float32,

    # Vegetation
    "tree_mask": np.bool_,
    "tree_density": np.float32,
    "forest_id": np.int32,

    # Ores / Rocks
    "ore_mask": np.bool_,
    "ore_count": np.int16,
    "ore_density": np.float32,
    "rock_mask": np.bool_,
    "rock_density": np.float32,

    # Soil
    "fertility": np.float32,
    "moisture": np.float32,

    # Biomes
    "biome_id": np.int32,
    "biome_simplified": np.int16,  
}

CONTINUOUS_01_KEYS = {
    "elev_norm", "slope", "flatness", "water_dist",
    "tree_density", "ore_density", "fertility",
    "moisture", "water_depth_norm",
}
