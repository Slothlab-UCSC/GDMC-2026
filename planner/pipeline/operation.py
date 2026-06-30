# planner/pipeline/operation.py
from __future__ import annotations
from typing import Any, Dict

import os
import time
import logging
from collections import Counter, defaultdict  

from terrain.pipeline.analyze import run_analysis as run_terrain

from ..core.engine import run as run_planner_engine
from ..core.environment import Environment
from ..io.export import write_all as write_outputs
from .options import (
    extract_terrain_opts, extract_planner_opts, normalize_planner_cfg
)

logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )

def _shelter_depths(plan) -> list[int]:
    G = defaultdict(list)
    for u, v, kind in getattr(plan, "edges", []):
        if kind == "road":
            G[u].append(v)
            G[v].append(u)
    depth = {0: 0}
    q = [0]
    while q:
        u = q.pop(0)
        for v in G[u]:
            if v not in depth:
                depth[v] = depth[u] + 1
                q.append(v)
    out = []
    for i, d in depth.items():
        try:
            if plan.sites[i].role in ("hub", "shelter"):
                out.append(d)
        except Exception:
            continue
    return out

def _log_planner_diagnostics(plan, cfg) -> None:
    """Emit a compact health report about the produced plan."""
    rc = Counter(getattr(s, "role", "?") for s in getattr(plan, "sites", []))
    depths = _shelter_depths(plan)
    H = plan.bounds.get("H", None) if hasattr(plan, "bounds") else None
    W = plan.bounds.get("W", None) if hasattr(plan, "bounds") else None

    logger.info("=== Planner Diagnostics ===")
    logger.info("Sites total: %s | by role: %s", len(getattr(plan, "sites", [])), dict(rc))
    logger.info(
        "Shelters: %s | max depth: %s | mean depth: %.2f",
        rc.get("shelter", 0),
        (max(depths) if depths else 0),
        ((sum(depths) / len(depths)) if depths else 0.0),
    )
    logger.info(
        "Shape: %s x %s | Auto MAX_SITES: %s",
        H, W, cfg.get("MAX_SITES"),
    )
    logger.info(
        "Local fill quota: %s | Branch prob/dist: %s / [%s, %s]",
        cfg.get("LOCAL_FILL_QUOTA"),
        cfg.get("BRANCH_PROB"),
        cfg.get("BRANCH_DIST_MIN"),
        cfg.get("BRANCH_DIST_MAX"),
    )
    logger.info(
        "Boundary: %s (margin %s) | Spacing alpha: %s | Force proportional: %s",
        cfg.get("BOUNDARY_POLICY"),
        cfg.get("BOUNDARY_MARGIN"),
        cfg.get("ALPHA_SPACING"),
        cfg.get("FORCE_PROPORTIONAL_SPACING"),
    )
    logger.info("Outposts cfg: %s", cfg.get("SELF_SUFF"))
    logger.info("===========================")

def _default_outdir() -> str:
    here = os.path.dirname(__file__)
    planner_root = os.path.normpath(os.path.join(here, ".."))
    return os.path.normpath(os.path.join(planner_root, "outputs"))

def _env_from_tm(tm: Any) -> Environment:
    origin = tm.metadata.get("origin")
    shape  = tm.metadata.get("shape")
    if origin is None or shape is None:
        raise ValueError("TerrainMap missing required metadata keys 'origin' and/or 'shape'.")
    xmin, zmin = int(origin[0]), int(origin[1])
    H, W = int(shape[0]), int(shape[1])
    return Environment(terrain=tm, xmin=xmin, zmin=zmin, H=H, W=W)

def run_settlement(world, dimension, selection, options) -> Dict[str, Any]:
    t0 = time.perf_counter()

    # ---- Normalize options ---------------------------------------------------
    logger.info("→ Normalizing planner options")
    terrain_opts = extract_terrain_opts(options)
    planner_ui, out_cfg = extract_planner_opts(options)
    cfg = normalize_planner_cfg(planner_ui)

    # ---- Terrain analysis ----------------------------------------------------
    logger.info("→ Starting terrain analysis")
    t_terrain0 = time.perf_counter()
    result = run_terrain(world, dimension, selection, terrain_opts)
    if isinstance(result, tuple) and len(result) == 2:
        terrain_info, tm = result
    else:
        terrain_info, tm = {}, result
    t_terrain = time.perf_counter() - t_terrain0
    logger.info(f"→ Terrain analysis complete in {t_terrain:.3f}s")

    # ---- Planner engine (signals + hub + growth) ----------------------------
    logger.info("→ Running settlement planner engine")
    t_plan0 = time.perf_counter()

    # Wrap TerrainMap into Environment so the engine gets what it expects
    env = _env_from_tm(tm)

    plan, fields = run_planner_engine(env, cfg)
    t_plan = time.perf_counter() - t_plan0
    logger.info(f"→ Planner produced {len(plan.sites)} site(s) in {t_plan:.3f}s")

    # ---- Diagnostics ---------------------------------------------------------
    _log_planner_diagnostics(plan, cfg)

    # ---- Outputs -------------------------------------------------------------
    outdir = (out_cfg.get("out_dir") or "").strip() or _default_outdir()
    os.makedirs(outdir, exist_ok=True)

    logger.info(f"→ Writing outputs to: {outdir}")
    t_out0 = time.perf_counter()
    try:
        write_outputs(
            plan, tm, outdir, cfg,
            render_png_flag=bool(out_cfg.get("render_png", True)),
            show_influence=bool(out_cfg.get("show_influence", True)),
            save_npz_flag=bool(out_cfg.get("save_npz", False)),
            background=out_cfg.get("background", "biome"),
            fields=fields,
        )
    finally:
        t_out = time.perf_counter() - t_out0
        logger.info(f"→ Outputs written in {t_out:.3f}s")

    # ---- Summary -------------------------------------------------------------
    total = time.perf_counter() - t0
    summary = {
        "terrain_summary": terrain_info,
        "sites": len(plan.sites),
        "theme": getattr(plan, "theme", "unknown"),
        "wrote": {"out_dir": outdir},
        "timings": {
            "terrain_sec": round(t_terrain, 3),
            "planner_sec": round(t_plan, 3),
            "outputs_sec": round(t_out, 3),
            "total_sec": round(total, 3),
        },
    }
    logger.info("========================================================")
    logger.info("SETTLEMENT PLANNING SUMMARY")
    logger.info("--------------------------------------------------------")
    logger.info(f"Sites: {summary['sites']} | Theme: {summary['theme']}")
    logger.info(f"Output dir: {outdir}")
    logger.info(
        f"Elapsed — terrain: {summary['timings']['terrain_sec']}s | "
        f"planner: {summary['timings']['planner_sec']}s | "
        f"outputs: {summary['timings']['outputs_sec']}s | "
        f"total: {summary['timings']['total_sec']}s"
    )
    logger.info("========================================================")

    return summary

class PlannerOperation:
    def __init__(self, world, options):
        self.world = world
        self.options = options
    def __call__(self, world, dimension, selection):
        return run_settlement(world, dimension, selection, self.options)
