from __future__ import annotations

import os
import numpy as np
import logging

from .render import write_ppm, _ensure_dir
from ..core.model import TerrainMap

logger = logging.getLogger(__name__)


def _get_water_depth_01(tm: TerrainMap) -> np.ndarray:
    wd = tm.layers.get("water_depth_norm")
    if wd is None:
        wd = tm.layers.get("water_depth")

    if wd is None:
        try:
            H, W = next(iter(tm.layers.values())).shape
        except StopIteration:
            shape = tm.metadata.get("shape")
            if shape is None:
                raise ValueError(
                    "TerrainMap has no layers and no 'shape' metadata; cannot infer dimensions for water overlay."
                )
            H, W = int(shape[0]), int(shape[1])
        return np.zeros((H, W), dtype=np.float32)

    wd = np.asarray(wd, dtype=np.float32)
    return np.clip(wd, 0.0, 1.0)


def export_overlays(tm: TerrainMap, out_dir: str) -> None:
    _ensure_dir(out_dir)

    # ---------- SUMMARY OVERLAY ----------
    try:
        Hn     = np.asarray(tm["elev_norm"], dtype=np.float32)
        slope  = np.clip(np.asarray(tm["slope"], dtype=np.float32), 0.0, 1.0)
        water  = tm["water_mask"].astype(bool, copy=False)
        wdepth = _get_water_depth_01(tm)
        trees  = np.clip(np.asarray(tm["tree_density"], dtype=np.float32), 0.0, 1.0)
        steep  = tm["steep_mask"].astype(bool, copy=False)
        shore  = tm["shore_mask"].astype(bool, copy=False)

        base = (Hn * 255.0).astype(np.uint8)
        rgb  = np.dstack([base, base, base]).astype(np.float32)
        rgb *= (1.0 - slope * 0.5)[..., None]

        rgb[..., 2] = np.maximum(rgb[..., 2], (wdepth * 255.0))
        if water.any():
            rgb[water] = np.clip(
                rgb[water] * 0.3 + np.array([0.0, 90.0, 255.0], dtype=np.float32) * 0.7, 0.0, 255.0
            )

        if shore.any():
            rgb[shore] = np.clip(
                rgb[shore] * 0.4 + np.array([235.0, 220.0, 160.0], dtype=np.float32) * 0.6, 0.0, 255.0
            )

        rgb[..., 1] = np.maximum(rgb[..., 1], (trees * 180.0))

        if steep.any():
            rgb[steep] = np.clip(
                rgb[steep] * 0.5 + np.array([180.0, 60.0, 60.0], dtype=np.float32) * 0.5, 0.0, 255.0
            )

        write_ppm(os.path.join(out_dir, "summary_overlay.ppm"), rgb.astype(np.uint8))
    except Exception as e:
        logger.warning(f"Summary overlay failed: {e}")

    # ---------- ECOLOGY OVERLAY ----------
    try:
        fert   = np.clip(np.asarray(tm["fertility"], dtype=np.float32), 0.0, 1.0)
        trees  = np.clip(np.asarray(tm["tree_density"], dtype=np.float32), 0.0, 1.0)
        water  = tm["water_mask"].astype(bool, copy=False)
        wdepth = _get_water_depth_01(tm)
        shore  = tm["shore_mask"].astype(bool, copy=False)
        height = np.clip(np.asarray(tm["elev_norm"], dtype=np.float32), 0.0, 1.0)

        fert_c   = fert   * 255.0
        trees_c  = trees  * 255.0
        water_c  = wdepth * 255.0
        height_c = height * 255.0

        rgb = np.dstack([
            np.maximum(height_c * 0.6, fert_c * 0.5),   # R = elevation + fertility
            np.maximum(fert_c,       trees_c * 0.9),    # G = vegetation richness
            np.maximum(water_c * 1.0, height_c * 0.4),  # B = water depth + base relief
        ]).clip(0.0, 255.0).astype(np.float32)

        if shore.any():
            rgb[shore] = np.clip(
                rgb[shore] * 0.4 + np.array([235.0, 220.0, 160.0], dtype=np.float32) * 0.6, 0.0, 255.0
            )

        try:
            if "biome_simplified" in tm.layers:
                bi = np.asarray(tm["biome_simplified"], dtype=np.int16)
                tint = np.zeros_like(rgb, dtype=np.float32)
                tint[bi == 1] = [60.0, 140.0, 60.0]    # forest
                tint[bi == 3] = [200.0, 200.0, 80.0]   # desert
                tint[bi == 5] = [180.0, 220.0, 255.0]  # snow
                tint[bi == 7] = [100.0, 140.0, 120.0]  # swamp
                rgb = np.clip(rgb * 0.8 + tint * 0.2, 0.0, 255.0)
        except Exception:
            pass

        write_ppm(os.path.join(out_dir, "ecology_overlay.ppm"), rgb.astype(np.uint8))
    except Exception as e:
        logger.warning(f"Ecology overlay failed: {e}")

    # ---------- TERRAIN RELIEF OVERLAY ----------
    try:
        elev = np.clip(np.asarray(tm["elev_norm"], dtype=np.float32), 0.0, 1.0)
        slope = np.clip(np.asarray(tm["slope"], dtype=np.float32), 0.0, 1.0)
        relz = np.asarray(tm["rel_height_z"], dtype=np.float32)
        rel  = (relz - relz.min()) / (relz.ptp() + 1e-6)
        rel  = np.clip(rel, 0.0, 1.0)

        gx, gz = np.gradient(elev)
        light_dir = np.array([1.0, 1.0], dtype=np.float32)
        norm = np.sqrt(gx * gx + gz * gz + 1.0)
        shade = (gx * light_dir[0] + gz * light_dir[1] + 1.0) / (2.0 * norm)
        shade = np.clip(shade, 0.0, 1.0)

        relief = elev * 0.6 + shade * 0.4 - slope * 0.2 + rel * 0.1
        relief = np.clip(relief, 0.0, 1.0)

        gray = (relief * 255.0).astype(np.uint8)
        rgb = np.dstack([gray, gray, gray]).astype(np.uint8)

        write_ppm(os.path.join(out_dir, "terrain_relief.ppm"), rgb)
    except Exception as e:
        logger.warning(f"Relief overlay failed: {e}")
