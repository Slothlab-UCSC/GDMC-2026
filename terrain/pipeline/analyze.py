from __future__ import annotations

import os
import time
import logging
from typing import Dict, Any, Tuple

import numpy as np
from amulet.api.selection import SelectionGroup
from amulet.api.level import BaseLevel
from amulet.api.data_types import Dimension

# Options
from .options import normalize_options

# Scan
from ..io.scan import scan_world_selection

# Features
from ..features import (
    water as water_feat,
    topography as topo_feat,
    vegetation as veg_feat,
    soil as soil_feat,
    ore as ore_feat,
    biomes as biomes_feat,
)

# Core model / assembly
from ..core.model import assemble_terrain_map, TerrainMap

# Visualization (optional)
try:
    from ..viz.render import export_quick_ppms
except Exception:
    export_quick_ppms = None

try:
    from ..viz.overlays import export_overlays
except Exception:
    export_overlays = None


logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )


# --------------------------------------------------------------------------------------
# Public entry: orchestrator
# --------------------------------------------------------------------------------------
def run_analysis(
    world: BaseLevel,
    dimension: Dimension,
    selection: SelectionGroup,
    options: Dict[str, Any] | None = None,
) -> Tuple[Dict[str, Any], TerrainMap]:
    """
    High-level pipeline to scan the world selection and compute terrain features.
    """
    t0 = time.perf_counter()
    cfg = normalize_options(options)

    # ---------------------------------------------------------------
    # Scan (scan.py already returns SOUTH-UP rasters)
    # ---------------------------------------------------------------
    logger.info("→ Scanning heightmap / feature hits")
    gv = (world.level_wrapper.platform, world.level_wrapper.version)

    H, surface_blocks, hits, biome_ids, scan_meta = scan_world_selection(
        world=world,
        dimension=str(dimension),
        selection=selection,
        cfg=cfg,
    )
    origin = tuple(scan_meta.get("origin", (0, 0)))
    biome_palette = scan_meta.get("biome_palette")

    # ---------------------------------------------------------------
    # Feature extraction (all modules now consume SOUTH-UP arrays)
    # ---------------------------------------------------------------
    logger.info("→ Analyzing water")
    W = water_feat.build(
        H=H,
        hits=hits,
        cfg=cfg,
        origin=origin,
        biome_ids=biome_ids,
        biome_palette=biome_palette,
        world=world if cfg.get("include_depth_scan", False) else None,
        dimension=str(dimension),
        game_version=gv,
    )

    logger.info("→ Computing topography")
    T = topo_feat.build(H=H, cfg=cfg, water_mask=W["layers"]["water_mask"])

    logger.info("→ Analyzing vegetation")
    V = veg_feat.build(H=H, hits=hits, cfg=cfg, origin=origin)

    logger.info("→ Scanning near-surface ores & rock")
    O = ore_feat.build(
        H=H,
        cfg=cfg,
        ore_count=scan_meta["ore_count"],
        rock_surface_mask=scan_meta["rock_surface_mask"],
    )

    logger.info("→ Estimating soil/fertility (from surface block map)")
    try:
        S = soil_feat.build(
            H=H,
            surface_blocks=surface_blocks,
            water_pkg=W,
            cfg=cfg,
        )
    except Exception as e:
        logger.warning(f"Soil module failed ({e}); substituting zeros.")
        HH, WW = H.shape
        S = {
            "layers": {
                "fertility": np.zeros((HH, WW), dtype=np.float32),
                "moisture": np.zeros((HH, WW), dtype=np.float32),
            },
            "extras": {"fertility_mask": np.zeros((HH, WW), dtype=bool)},
            "metadata": {},
        }

    # ---------------------------------------------------------------
    # Biomes (always-on)
    # ---------------------------------------------------------------
    logger.info("→ Building biome derivatives")
    B = biomes_feat.build(
        biome_ids=biome_ids,
        cfg=cfg,
        biome_palette=biome_palette or [],
        layers_for_stats={
            "fertility": S["layers"]["fertility"],
            "tree_density": V["layers"]["tree_density"],
            "water_dist": W["layers"]["water_dist"],
        },
    )

    # ---------------------------------------------------------------
    # Assemble TerrainMap (south-up contract)
    # ---------------------------------------------------------------
    logger.info("→ Assembling TerrainMap")

    layers = {
        # Topography
        "height": H.astype(np.int16),
        "elev_norm": T["layers"]["elev_norm"],
        "slope": T["layers"]["slope"],
        "steep_mask": T["layers"]["steep_mask"],
        "flatness": T["layers"]["flatness"],
        "rel_height_z": T["layers"]["rel_height_z"],
        "mountain_mask": T["layers"]["mountain_mask"],
        "valley_mask": T["layers"]["valley_mask"],

        # Water
        "water_mask": W["layers"]["water_mask"],
        "water_body_id": W["layers"]["water_body_id"],
        "water_type": W["layers"]["water_type"],
        "shore_mask": W["layers"]["shore_mask"],
        "shore_type": W["layers"]["shore_type"],
        "water_depth": W["layers"]["water_depth"],
        "water_depth_norm": W["layers"]["water_depth_norm"],
        "water_dist": W["layers"]["water_dist"],

        # Vegetation
        "tree_mask": V["layers"]["tree_mask"],
        "tree_density": V["layers"]["tree_density"],
        "forest_id": V["layers"]["forest_id"],

        # Ores / rock
        "ore_mask": O["layers"]["ore_mask"],
        "ore_count": O["layers"]["ore_count"],
        "ore_density": O["layers"]["ore_density"],
        "rock_mask": O["layers"]["rock_mask"],
        "rock_density": O["layers"]["rock_density"],

        # Soil
        "fertility": S["layers"]["fertility"],
        "moisture": S["layers"]["moisture"],

        # Biomes (always included)
        "biome_id": B["layers"]["biome_id"],
        "biome_simplified": B["layers"]["biome_simplified"],
    }

    extras: Dict[str, Any] = {
        "hits": hits,
        "surface_blocks": surface_blocks,
        "rel_height": T.get("extras", {}).get("rel_height"),
        "water_type_palette": W["extras"].get("water_type_palette"),
        "shore_type_palette": W["extras"].get("shore_type_palette"),
        "biome_palette": B["extras"]["biome_palette"],
        "biome_simplified_palette": B["extras"]["biome_simplified_palette"],
        "biome_masks": B["extras"]["biome_masks"],
        "per_biome_stats": B["extras"]["per_biome_stats"],
    }

    tm = assemble_terrain_map(
        layers=layers,
        extras=extras,
        origin=origin,
        biome_palette=biome_palette,
    )

    # ---------------------------------------------------------------
    # Save + Visualization
    # ---------------------------------------------------------------
    outdir = os.path.join(os.path.dirname(__file__), "..", "outputs")
    outdir = os.path.normpath(outdir)
    os.makedirs(outdir, exist_ok=True)
    ts = time.strftime("%Y%m%d_%H%M%S")

    saved_path: str | None = None  # <-- start as None (truthful default)
    if cfg.get("save_npz", True):
        saved_path = os.path.join(outdir, f"terrain_map_{ts}.npz")
        tm.save(saved_path)  # instance method
        logger.info(f"→ Saved TerrainMap: {saved_path}")
    else:
        logger.info("→ Save disabled (save_npz=False); not writing .npz")

    if cfg.get("export_quick_ppms", False) and export_quick_ppms:
        ppm_dir = os.path.join(outdir, "quick_ppms", ts)
        export_quick_ppms(tm, ppm_dir)

    if cfg.get("generate_visuals", True) and export_overlays:
        plots_dir = os.path.join(outdir, "plots", ts)
        try:
            export_overlays(tm, plots_dir)
            logger.info(f"→ Visualization overlays written to: {plots_dir}")
        except Exception as e:
            logger.warning(f"Overlay export failed: {e}")

    # ---------------------------------------------------------------
    # Summary
    # ---------------------------------------------------------------
    elapsed = time.perf_counter() - t0
    info = {
        "shape": tm.metadata.get("shape"),
        "origin": tm.metadata.get("origin"),
        "saved_path": saved_path,  # None when not saved
        "elapsed_sec": round(elapsed, 3),
        "water_components": int(np.unique(layers["water_body_id"][layers["water_body_id"] >= 0]).size),
        "forest_components": int(np.unique(layers["forest_id"][layers["forest_id"] >= 0]).size),
        "ore_cells": int(layers["ore_mask"].sum()),
        "rock_cells": int(layers["rock_mask"].sum()),
    }

    logger.info("========================================================")
    logger.info("TERRAIN ANALYSIS SUMMARY")
    logger.info("--------------------------------------------------------")
    logger.info(f"Shape: {info['shape']}, Origin: {info['origin']}")
    logger.info(f"Elapsed time: {info['elapsed_sec']}s")
    logger.info(f"Water bodies: {info['water_components']} | Forests: {info['forest_components']}")
    logger.info(f"Ore cells: {info['ore_cells']} | Rock cells: {info['rock_cells']}")
    if saved_path:
        logger.info(f"Saved map: {saved_path}")
    else:
        logger.info("Saved map: (not saved; save_npz=False)")
    logger.info("========================================================")
    logger.info(f"→ Terrain analysis complete in {elapsed:.3f}s")

    return info, tm


def TerrainAnalyzerOperation(world, dim, sel, opt):
    """Compatibility shim for older callers."""
    return run_analysis(world, dim, sel, opt)
