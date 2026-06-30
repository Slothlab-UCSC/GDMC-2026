from __future__ import annotations
from typing import Dict, List, Tuple
import logging
import numpy as np
from collections import deque

from .model import BuildRegion, Parcel, GenerationContext
from ..utils.constants import (
    ROAD_WIDTH_DEFAULT, ROAD_SPACING_DEFAULT, PLOT_SIZE_DEFAULT,
    FOUNDATION_DEPTH, ROAD_BLOCK,
    FOUNDATION_TOP_BLOCK, FOUNDATION_FILL_BLOCK,
)
from ..utils.world_edit import set_block, clear_column
from ..utils.geometry import lateral_offsets


logger = logging.getLogger(__name__)

def _build_surface_and_buildable(ctx: GenerationContext, region: BuildRegion):
    (x1, z1, x2, z2) = region.bbox
    width, depth = x2 - x1, z2 - z1
    surface = np.zeros((width, depth), dtype=np.int16)
    buildable = np.ones((width, depth), dtype=bool)

    missing_height = 0
    water_cells = 0

    for i in range(width):
        wx = x1 + i
        for j in range(depth):
            wz = z1 + j
            h = ctx.height_at(wx, wz)
            if h is None:
                surface[i, j] = 64
                buildable[i, j] = False
                missing_height += 1
                continue
            surface[i, j] = h
            if ctx.is_water(wx, wz):
                buildable[i, j] = False
                water_cells += 1

    logger.info(
        "[roads] Region(site=%d role=%s) surface built: size=(%d,%d), "
        "missing_height=%d, water_cells=%d",
        region.site_index, getattr(region, "role", "?"),
        width, depth, missing_height, water_cells,
    )
    return surface, buildable, x1, z1


def _build_hub_grid(
    ctx: GenerationContext,
    region_index: int,
    region: BuildRegion,
    plot_side: int,
    road_width: int,
):
    world, gv, dim = ctx.world, ctx.gv, ctx.dimension
    (x1, z1, x2, z2) = region.bbox
    sx, sz = region.center_xz

    surface, buildable, x1, z1 = _build_surface_and_buildable(ctx, region)
    width, depth = surface.shape
    if width <= 0 or depth <= 0:
        logger.info(
            "[roads] hub region#%d has non-positive size: width=%d depth=%d → skipping",
            region_index, width, depth,
        )
        return [], []

    plot_side = max(6, int(plot_side))
    road_width = max(2, int(road_width))

    pattern_w_req = 3 * plot_side + 4 * road_width
    pattern_d_req = 3 * plot_side + 4 * road_width

    if pattern_w_req > width or pattern_d_req > depth:
        max_plot_x = max(4, (width - 4 * road_width) // 3)
        max_plot_z = max(4, (depth - 4 * road_width) // 3)
        plot_side = max(4, min(plot_side, max_plot_x, max_plot_z))
        pattern_w_req = 3 * plot_side + 4 * road_width
        pattern_d_req = 3 * plot_side + 4 * road_width
        if pattern_w_req <= 0 or pattern_d_req <= 0:
            logger.info(
                "[roads] hub region#%d too small for 3x3 grid even after shrink; skipping",
                region_index,
            )
            return [], []

    pattern_x1 = sx - pattern_w_req // 2
    pattern_z1 = sz - pattern_d_req // 2
    pattern_x2 = pattern_x1 + pattern_w_req
    pattern_z2 = pattern_z1 + pattern_d_req

    if pattern_x1 < x1:
        shift = x1 - pattern_x1
        pattern_x1 += shift
        pattern_x2 += shift
    if pattern_x2 > x2:
        shift = pattern_x2 - x2
        pattern_x1 -= shift
        pattern_x2 -= shift

    if pattern_z1 < z1:
        shift = z1 - pattern_z1
        pattern_z1 += shift
        pattern_z2 += shift
    if pattern_z2 > z2:
        shift = pattern_z2 - z2
        pattern_z1 -= shift
        pattern_z2 -= shift

    logger.info(
        "[roads] hub region#%d using 3x3 grid: plot_side=%d road_width=%d pattern=(%d,%d)-(%d,%d)",
        region_index,
        plot_side,
        road_width,
        pattern_x1,
        pattern_z1,
        pattern_x2,
        pattern_z2,
    )

    road_x_bands: List[Tuple[int, int]] = []
    road_z_bands: List[Tuple[int, int]] = []
    plot_x_ranges: List[Tuple[int, int]] = []
    plot_z_ranges: List[Tuple[int, int]] = []

    cx = pattern_x1
    for col in range(3):
        road_x_bands.append((cx, cx + road_width - 1))
        cx += road_width
        px1 = cx
        px2 = px1 + plot_side
        plot_x_ranges.append((px1, px2))
        cx = px2
    road_x_bands.append((cx, cx + road_width - 1))

    cz = pattern_z1
    for row in range(3):
        road_z_bands.append((cz, cz + road_width - 1))
        cz += road_width
        pz1 = cz
        pz2 = pz1 + plot_side
        plot_z_ranges.append((pz1, pz2))
        cz = pz2
    road_z_bands.append((cz, cz + road_width - 1))

    def _in_band(val: int, bands: List[Tuple[int, int]]) -> bool:
        for lo, hi in bands:
            if lo <= val <= hi:
                return True
        return False

    road_heights: Dict[Tuple[int, int], int] = {}
    road_cells: List[Tuple[int, int]] = []

    for wx in range(pattern_x1, pattern_x2):
        i = wx - x1
        if not (0 <= i < width):
            continue
        for wz in range(pattern_z1, pattern_z2):
            j = wz - z1
            if not (0 <= j < depth):
                continue
            if not buildable[i, j]:
                continue

            if _in_band(wx, road_x_bands) or _in_band(wz, road_z_bands):
                h = int(surface[i, j])
                road_heights[(wx, wz)] = h
                buildable[i, j] = False

    for (wx, wz), h in road_heights.items():
        clear_column(world, gv, dim, wx, wz, h + 1, h + 3)
        set_block(world, gv, dim, wx, h, wz, ROAD_BLOCK)
        road_cells.append((wx, wz))

    parcels: List[Parcel] = []

    for row in range(3):
        pz1, pz2 = plot_z_ranges[row]
        for col in range(3):
            px1, px2 = plot_x_ranges[col]

            heights = [
                int(surface[x - x1, z - z1])
                for x in range(px1, px2)
                for z in range(pz1, pz2)
                if 0 <= x - x1 < width and 0 <= z - z1 < depth
            ]
            if not heights:
                continue

            h = int(np.median(heights))
            usage = "park" if (row == 1 and col == 1) else "house"

            parcels.append(
                Parcel(
                    region_index=region_index,
                    site_index=region.site_index,
                    bbox=(px1, pz1, px2, pz2),
                    y=h + 1,
                    usage=usage,
                )
            )

    for parcel in parcels:
        px1, pz1, px2, pz2 = parcel.bbox
        base_y = int(parcel.y) - 1
        for wx in range(px1, px2):
            for wz in range(pz1, pz2):
                for dy in range(-FOUNDATION_DEPTH, 1):
                    mat = FOUNDATION_TOP_BLOCK if dy == 0 else FOUNDATION_FILL_BLOCK
                    set_block(world, gv, dim, wx, base_y + dy, wz, mat)

    logger.info(
        "[roads] hub region#%d completed: %d road cells, %d parcel(s)",
        region_index,
        len(road_cells),
        len(parcels),
    )

    return road_cells, parcels


def _choose_grid_lines(x1, x2, z1, z2, center_x, center_z, road_width, spacing):
    def _lines_1d(lo, hi, c):
        hi -= 1
        lines = {c}
        offset = spacing
        while c - offset >= lo + road_width:
            lines.add(c - offset)
            offset += spacing
        offset = spacing
        while c + offset <= hi - road_width:
            lines.add(c + offset)
            offset += spacing
        return sorted(lines)

    return _lines_1d(x1, x2, center_x), _lines_1d(z1, z2, center_z)


def build_local_roads(ctx: GenerationContext, region_index: int, region: BuildRegion):
    world, gv, dim = ctx.world, ctx.gv, ctx.dimension
    (x1, z1, x2, z2) = region.bbox
    role = (getattr(region, "role", "") or "").lower()

    logger.info(
        "[roads] build_local_roads: region#%d site=%d role=%s bbox=%s",
        region_index, region.site_index, role, region.bbox,
    )

    if role == "hub":
        base_road_width = int(ctx.cfg.get("road_width", ROAD_WIDTH_DEFAULT))
        hub_road_width = max(2, int(ctx.cfg.get("hub_road_width", base_road_width)))
        hub_plot_size = max(4, int(ctx.cfg.get("hub_plot_size", 14)))
        return _build_hub_grid(
            ctx,
            region_index,
            region,
            plot_side=hub_plot_size,
            road_width=hub_road_width,
        )

    if role not in {"shelter"}:
        logger.info(
            "[roads] region#%d role=%s → no local grid/plots (providers get towers + connectors only)",
            region_index,
            role,
        )
        return [], []

    surface, buildable, x1, z1 = _build_surface_and_buildable(ctx, region)
    width, depth = surface.shape
    if width <= 0 or depth <= 0:
        logger.info(
            "[roads] region#%d has non-positive size: width=%d depth=%d → skipping",
            region_index, width, depth,
        )
        return [], []

    sx, sz = region.center_xz

    road_width_cfg = int(ctx.cfg.get("road_width", ROAD_WIDTH_DEFAULT))
    road_width = max(2, road_width_cfg)

    spacing_cfg = int(ctx.cfg.get("road_spacing", ROAD_SPACING_DEFAULT))
    spacing = max(road_width + 4, spacing_cfg)

    offsets = lateral_offsets(road_width)
    min_off = min(offsets)
    max_off = max(offsets)
    half_w = max(abs(min_off), abs(max_off))

    desired_plot = int(ctx.cfg.get("plot_size", PLOT_SIZE_DEFAULT))
    desired_plot = max(4, desired_plot)
    min_plot_side = max(6, desired_plot // 2)

    logger.info(
        "[roads] region#%d role=%s center=(%d,%d) road_width=%d spacing=%d "
        "target_plot=%d min_plot=%d",
        region_index, role, sx, sz, road_width, spacing, desired_plot, min_plot_side,
    )

    x2, z2 = x1 + width, z1 + depth
    x_lines, z_lines = _choose_grid_lines(x1, x2, z1, z2, sx, sz, road_width, spacing)
    x_sorted, z_sorted = sorted(x_lines), sorted(z_lines)

    logger.info(
        "[roads] region#%d grid lines: x_lines=%d (sample=%s) z_lines=%d (sample=%s)",
        region_index,
        len(x_sorted), x_sorted[:5],
        len(z_sorted), z_sorted[:5],
    )

    parcels: List[Parcel] = []

    used_x_indices: set[int] = set()
    used_z_indices: set[int] = set()

    if len(x_sorted) >= 2 and len(z_sorted) >= 2:
        for xi in range(len(x_sorted) - 1):
            prev_cx = x_sorted[xi]
            next_cx = x_sorted[xi + 1]

            prev_right = prev_cx + max_off
            next_left = next_cx + min_off

            raw_left = prev_right + 1
            raw_right = next_left

            avail_w = raw_right - raw_left
            if avail_w < min_plot_side:
                continue

            for zi in range(len(z_sorted) - 1):
                prev_cz = z_sorted[zi]
                next_cz = z_sorted[zi + 1]

                prev_bottom = prev_cz + max_off
                next_top = next_cz + min_off

                raw_top = prev_bottom + 1
                raw_bottom = next_top

                avail_d = raw_bottom - raw_top
                if avail_d < min_plot_side:
                    continue

                side = min(desired_plot, avail_w, avail_d)
                if side < min_plot_side:
                    continue

                extra_w = avail_w - side
                extra_d = avail_d - side

                px1 = raw_left + extra_w // 2
                px2 = px1 + side

                pz1 = raw_top + extra_d // 2
                pz2 = pz1 + side

                heights = [
                    int(surface[x - x1, z - z1])
                    for x in range(px1, px2)
                    for z in range(pz1, pz2)
                    if 0 <= x - x1 < width and 0 <= z - z1 < depth
                ]
                if not heights:
                    continue

                h = int(np.median(heights))

                parcels.append(
                    Parcel(
                        region_index,
                        region.site_index,
                        (px1, pz1, px2, pz2),
                        h + 1,
                        "house",
                    )
                )

                used_x_indices.add(xi)
                used_x_indices.add(xi + 1)
                used_z_indices.add(zi)
                used_z_indices.add(zi + 1)

    if not parcels:
        logger.info(
            "[roads] region#%d role=%s produced 0 parcels; skipping local grid.",
            region_index, role,
        )
        return [], []

    used_x_lines = sorted({x_sorted[i] for i in used_x_indices if 0 <= i < len(x_sorted)})
    used_z_lines = sorted({z_sorted[i] for i in used_z_indices if 0 <= i < len(z_sorted)})

    plot_min_x = min(p.bbox[0] for p in parcels)
    plot_max_x = max(p.bbox[2] for p in parcels)
    plot_min_z = min(p.bbox[1] for p in parcels)
    plot_max_z = max(p.bbox[3] for p in parcels)

    grid_x_min = max(x1, plot_min_x - half_w - 1)
    grid_x_max = min(x2, plot_max_x + half_w + 1)
    grid_z_min = max(z1, plot_min_z - half_w - 1)
    grid_z_max = min(z2, plot_max_z + half_w + 1)

    road_heights: Dict[Tuple[int, int], int] = {}

    for cx in used_x_lines:
        for wz in range(grid_z_min, grid_z_max):
            dz = wz - z1
            if not (0 <= dz < depth):
                continue
            for off in offsets:
                wx = cx + off
                if not (x1 <= wx < x2):
                    continue
                i = wx - x1
                j = dz
                if not buildable[i, j]:
                    continue
                road_heights[(wx, wz)] = int(surface[i, j])
                buildable[i, j] = False

    for cz in used_z_lines:
        for wx in range(grid_x_min, grid_x_max):
            dx = wx - x1
            if not (0 <= dx < width):
                continue
            for off in offsets:
                wz = cz + off
                if not (z1 <= wz < z2):
                    continue
                j = wz - z1
                i = dx
                if not buildable[i, j]:
                    continue
                road_heights[(wx, wz)] = int(surface[i, j])
                buildable[i, j] = False

    road_cells: List[Tuple[int, int]] = []
    for (wx, wz), h in road_heights.items():
        clear_column(world, gv, dim, wx, wz, h + 1, h + 3)
        set_block(world, gv, dim, wx, h, wz, ROAD_BLOCK)
        road_cells.append((wx, wz))

    logger.info(
        "[roads] region#%d carved %d road cells",
        region_index, len(road_cells),
    )

    for parcel in parcels:
        px1, pz1, px2, pz2 = parcel.bbox
        base_y = int(parcel.y) - 1
        for wx in range(px1, px2):
            for wz in range(pz1, pz2):
                for dy in range(-FOUNDATION_DEPTH, 1):
                    mat = FOUNDATION_TOP_BLOCK if dy == 0 else FOUNDATION_FILL_BLOCK
                    set_block(world, gv, dim, wx, base_y + dy, wz, mat)

    logger.info(
        "[roads] region#%d completed: %d road cells, %d parcel(s)",
        region_index, len(road_cells), len(parcels),
    )

    return road_cells, parcels
