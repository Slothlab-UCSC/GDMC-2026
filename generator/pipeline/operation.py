from __future__ import annotations

from typing import Any, Dict, Tuple

import os
import time
import logging
import inspect
from collections import Counter

from amulet.api.selection import SelectionGroup
from amulet.api.level import BaseLevel
from amulet.api.data_types import Dimension

from terrain.pipeline.analyze import run_analysis as run_terrain

from planner.core.environment import Environment
from planner.core.engine import run as run_planner_engine
from planner.pipeline.options import normalize_planner_cfg

from ..core.model import GenerationContext
from ..core import layout, roads, buildings, connect
from ..io.export import write_summary_json
from .options import normalize_generator_cfg

logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )


def _env_from_tm(tm: Any) -> Environment:
    origin = tm.metadata.get("origin")
    shape = tm.metadata.get("shape")
    if origin is None or shape is None:
        raise ValueError("TerrainMap missing required metadata keys 'origin' and/or 'shape'.")
    xmin, zmin = int(origin[0]), int(origin[1])
    H, W = int(shape[0]), int(shape[1])
    return Environment(terrain=tm, xmin=xmin, zmin=zmin, H=H, W=W)


def _planner_default_outdir_via_export() -> str:
    import planner.io.export as planner_export

    here = os.path.dirname(inspect.getfile(planner_export))
    planner_root = os.path.normpath(os.path.join(here, ".."))
    return os.path.normpath(os.path.join(planner_root, "outputs"))


def run_generation(
    world: BaseLevel,
    dimension: Dimension,
    selection: SelectionGroup,
    options: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    t0 = time.perf_counter()

    gcfg = normalize_generator_cfg(options or {})

    terrain_opts: Dict[str, Any] | None = gcfg.get("terrain") or None
    planner_ui: Dict[str, Any] = gcfg.get("planner") or {}
    build_local_roads_flag: bool = bool(gcfg.get("build_local_roads", True))
    build_structures_flag: bool = bool(gcfg.get("build_structures", True))
    connect_edges_flag: bool = bool(gcfg.get("connect_edges", True))

    # --- High-level generator config debug -----------------------------------
    logger.info(
        "→ Generator config flags: local_roads=%s, structures=%s, connect_edges=%s",
        build_local_roads_flag,
        build_structures_flag,
        connect_edges_flag,
    )
    logger.info("→ Generator seed: %s", gcfg.get("seed"))
    logger.info(
        "→ Generator roles_with_regions (if present): %s",
        gcfg.get("roles_with_regions", "default (hub,shelter,providers)"),
    )
    logger.info(
        "→ Generator local road params: width=%s, spacing=%s, plot_size=%s",
        gcfg.get("road_width"),
        gcfg.get("road_spacing"),
        gcfg.get("plot_size"),
    )
    logger.info(
        "→ Generator hub grid overrides: hub_road_width=%s, hub_plot_size=%s",
        gcfg.get("hub_road_width"),
        gcfg.get("hub_plot_size"),
    )

    # --- Terrain analysis ----------------------------------------------------
    logger.info("→ Settlement generator: starting terrain analysis")
    t_terrain0 = time.perf_counter()

    result = run_terrain(world, dimension, selection, terrain_opts)
    if isinstance(result, tuple) and len(result) == 2:
        terrain_info, tm = result
    else:
        terrain_info, tm = {}, result

    t_terrain = time.perf_counter() - t_terrain0
    logger.info("→ Terrain analysis complete in %.3fs", t_terrain)

    # --- Planner -------------------------------------------------------------
    logger.info("→ Settlement generator: running planner engine")
    t_plan0 = time.perf_counter()

    planner_cfg = normalize_planner_cfg(planner_ui)
    env = _env_from_tm(tm)
    plan, fields = run_planner_engine(env, planner_cfg)

    t_plan = time.perf_counter() - t_plan0
    logger.info("→ Planner produced %d site(s) in %.3fs", len(plan.sites), t_plan)

    role_counts = Counter(getattr(s, "role", "?") for s in getattr(plan, "sites", []))
    logger.info("   Planner site roles: %s", dict(role_counts))
    n_edges = len(getattr(plan, "edges", []))
    logger.info("   Planner edges: %d", n_edges)
    if n_edges:
        logger.info("   Planner edges (up to 5): %s", plan.edges[:5])

    try:
        from planner.io.export import write_all as planner_write_all  # type: ignore

        outdir_planner = _planner_default_outdir_via_export()
        os.makedirs(outdir_planner, exist_ok=True)

        planner_write_all(
            plan,
            tm,
            outdir_planner,
            planner_cfg,
            render_png_flag=True,
            show_influence=True,
            save_npz_flag=False,
            background="biome",
            fields=fields,
        )
    except Exception as e:
        logger.warning("Planner visualization export failed: %s", e)

    gv: Tuple[str, Tuple[int, int, int]] = (
        world.level_wrapper.platform,
        world.level_wrapper.version,
    )
    ctx = GenerationContext(
        world=world,
        dimension=dimension,
        terrain=tm,
        plan=plan,
        gv=gv,
        cfg=gcfg,
    )

    # --- Layout --------------------------------------------------------------
    t_layout0 = time.perf_counter()
    regions = layout.make_build_regions(ctx)
    t_layout = time.perf_counter() - t_layout0
    logger.info("→ Layout created %d build region(s) in %.3fs", len(regions), t_layout)

    if regions:
        per_role = Counter(getattr(r, "role", "?") for r in regions)
        logger.info("   Regions by role: %s", dict(per_role))
        logger.info(
            "   Region bboxes (first up to 5): %s",
            [r.bbox for r in regions[:5]],
        )

    # --- Local roads + parcels ----------------------------------------------
    t_roads0 = time.perf_counter()
    all_parcels = []
    total_road_cells = 0

    if build_local_roads_flag and regions:
        for r_idx, region in enumerate(regions):
            logger.info(
                "   [roads] Building local roads for region #%d (site=%d, role=%s, bbox=%s)",
                r_idx,
                region.site_index,
                region.role,
                region.bbox,
            )
            road_cells, parcels = roads.build_local_roads(ctx, r_idx, region)
            region.road_cells = road_cells
            region.parcels = parcels
            total_road_cells += len(road_cells)
            all_parcels.extend(parcels)
            logger.info(
                "   [roads] Region #%d: %d road cells, %d parcel(s)",
                r_idx,
                len(road_cells),
                len(parcels),
            )
    else:
        if not build_local_roads_flag:
            logger.info("→ Local roads disabled by config.")
        if not regions:
            logger.info("→ Skipping local roads: no build regions.")

    t_roads = time.perf_counter() - t_roads0
    logger.info(
        "→ Local roads built in %.3fs (%d road cells, %d parcel(s))",
        t_roads,
        total_road_cells,
        len(all_parcels),
    )

    # --- Connectors (build BEFORE structures so roads don't punch holes) ----
    t_conn0 = time.perf_counter()
    connector_segments = []

    if connect_edges_flag and regions:
        try:
            logger.info("→ Building connector roads between regions...")
            res = connect.build_connectors(ctx, regions)
        except Exception as e:
            logger.warning("Connector build failed: %s", e)
            res = []
        connector_segments = res or []
    else:
        if not connect_edges_flag:
            logger.info("→ Connector roads disabled by config.")
        if not regions:
            logger.info("→ Skipping connectors: no build regions.")

    t_conn = time.perf_counter() - t_conn0

    # Aggregate connector stats from RoadSegment metadata
    if connector_segments:
        total_connect_cells = sum(len(seg.cells) for seg in connector_segments)
        main_segments = sum(
            1 for seg in connector_segments if getattr(seg, "kind", "main") == "main"
        )
        aux_segments = sum(
            1 for seg in connector_segments if getattr(seg, "kind", "aux") == "aux"
        )
        max_seg_len = max((len(seg.cells) for seg in connector_segments), default=0)
    else:
        total_connect_cells = 0
        main_segments = 0
        aux_segments = 0
        max_seg_len = 0

    logger.info(
        "→ Connectors built in %.3fs (%d segment(s): %d main, %d aux, %d cell(s) total, max_len=%d)",
        t_conn,
        len(connector_segments),
        main_segments,
        aux_segments,
        total_connect_cells,
        max_seg_len,
    )

    # --- Structures ----------------------------------------------------------
    t_struct0 = time.perf_counter()
    structure_counts: Dict[str, int] = {}

    if build_structures_flag:
        logger.info(
            "→ Placing structures (parcels=%d, sites=%d)",
            len(all_parcels),
            len(getattr(ctx.plan, "sites", [])),
        )
        structure_counts = buildings.place_structures(ctx, all_parcels)
    else:
        logger.info("→ Structure placement disabled by config.")

    t_struct = time.perf_counter() - t_struct0
    logger.info(
        "→ Structures built in %.3fs (total structures: %d)",
        t_struct,
        sum(structure_counts.values()),
    )

    # --- Summary + JSON ------------------------------------------------------
    total = time.perf_counter() - t0

    summary: Dict[str, Any] = {
        "terrain_summary": terrain_info,
        "planner_cfg": planner_cfg,
        "generator_cfg": gcfg,
        "sites": len(plan.sites),
        "regions": len(regions),
        "parcels": len(all_parcels),
        "roads": {
            "local_cells": total_road_cells,
            "connect_segments": len(connector_segments),
            "connect_segments_main": main_segments,
            "connect_segments_aux": aux_segments,
            "connect_cells": total_connect_cells,
            "connect_max_segment_len": max_seg_len,
        },
        "structures": structure_counts,
        "timings": {
            "terrain_sec": round(t_terrain, 3),
            "planner_sec": round(t_plan, 3),
            "layout_sec": round(t_layout, 3),
            "roads_sec": round(t_roads, 3),
            "structures_sec": round(t_struct, 3),
            "connectors_sec": round(t_conn, 3),
            "total_sec": round(total, 3),
        },
    }

    here = os.path.dirname(__file__)
    root = os.path.normpath(os.path.join(here, ".."))
    out_dir = os.path.normpath(os.path.join(root, "outputs"))
    summary_path = write_summary_json(out_dir, summary)
    logger.info("→ Generator summary written to: %s", summary_path)

    logger.info("========================================================")
    logger.info("SETTLEMENT GENERATION SUMMARY")
    logger.info("--------------------------------------------------------")
    logger.info("Sites: %s | Regions: %s", summary["sites"], summary["regions"])
    logger.info(
        "Parcels: %s | Structures: %s",
        summary["parcels"],
        summary["structures"],
    )
    logger.info("Timings: %s", summary["timings"])
    logger.info("========================================================")

    return summary


class SettlementGeneratorOperation:
    def __init__(self, world, options):
        self.world = world
        self.options = options or {}

    def __call__(self, world, dimension, selection):
        return run_generation(world, dimension, selection, self.options)
