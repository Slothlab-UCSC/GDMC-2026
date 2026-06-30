from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np
import logging
from dataclasses import dataclass, field

from .model import BuildRegion, GenerationContext, RoadSegment
from .pathfinding import pathfind
from ..utils.world_edit import clear_column, set_block
from ..utils.geometry import lateral_offsets
from ..utils.constants import (
    TORCH_BLOCK,
    CONNECT_TORCH_STEP,
    MAIN_ROAD_MIX,
    AUX_ROAD_MIX,
    BRIDGE_ARCH_MIN_LEN,
    BRIDGE_ARCH_MAX_RISE,
    MAIN_BRIDGE_DECK_BLOCK,
    MAIN_BRIDGE_SUPPORT_BLOCK,
    MAIN_BRIDGE_WALL_BLOCK,
    AUX_BRIDGE_DECK_BLOCK,
    AUX_BRIDGE_SUPPORT_BLOCK,
)

logger = logging.getLogger(__name__)

XZ = Tuple[int, int]


@dataclass
class _ConnectorState:
    ctx: GenerationContext
    regions: List[BuildRegion]
    regions_by_site: Dict[int, BuildRegion]
    rng: np.random.Generator
    main_offsets: List[int]
    aux_offsets: List[int]
    road_kind_at: Dict[XZ, str] = field(default_factory=dict)
    main_cells: set[XZ] = field(default_factory=set)
    cell_hits: Dict[XZ, int] = field(default_factory=dict)
    segments: List[RoadSegment] = field(default_factory=list)
    built_edges: List[Tuple[int, int, bool]] = field(default_factory=list)

    @property
    def plan(self):
        return self.ctx.plan

    @property
    def world(self):
        return self.ctx.world

    @property
    def gv(self):
        return self.ctx.gv

    @property
    def dim(self):
        return self.ctx.dimension


def _site_center(plan, idx: int) -> XZ:
    s = plan.sites[idx]
    x, z = s.xz
    return int(x), int(z)


def _pick_region_entry(
    plan,
    regions_by_site: Dict[int, BuildRegion],
    site_idx: int,
    toward_xz: XZ,
) -> XZ:

    region = regions_by_site.get(site_idx)
    if region is None or not region.road_cells:
        logger.debug(
            "[connect] _pick_region_entry: site %d has no region/road_cells; "
            "falling back to site centre",
            site_idx,
        )
        return _site_center(plan, site_idx)

    tx, tz = toward_xz
    xs = [x for (x, _) in region.road_cells]
    zs = [z for (_, z) in region.road_cells]
    if not xs or not zs:
        return _site_center(plan, site_idx)

    min_x, max_x = min(xs), max(xs)
    min_z, max_z = min(zs), max(zs)

    role = (getattr(region, "role", "") or "").lower()
    centre_x, centre_z = region.center_xz

    if role in {"hub", "shelter"}:
        north_cells: List[XZ] = []
        south_cells: List[XZ] = []
        west_cells: List[XZ] = []
        east_cells: List[XZ] = []

        for (x, z) in region.road_cells:
            is_corner = (
                (x == min_x or x == max_x) and (z == min_z or z == max_z)
            )
            if is_corner:
                continue

            if z == min_z:
                north_cells.append((x, z))
            if z == max_z:
                south_cells.append((x, z))
            if x == min_x:
                west_cells.append((x, z))
            if x == max_x:
                east_cells.append((x, z))

        def _side_midpoint(tag: str) -> XZ:
            if tag == "N":
                return ((min_x + max_x) // 2, min_z)
            if tag == "S":
                return ((min_x + max_x) // 2, max_z)
            if tag == "W":
                return (min_x, (min_z + max_z) // 2)
            # "E"
            return (max_x, (min_z + max_z) // 2)

        def _closest_to_mid(cells: List[XZ], mid: XZ) -> XZ | None:
            if not cells:
                return None
            mx, mz = mid
            return min(
                cells,
                key=lambda p: abs(p[0] - mx) + abs(p[1] - mz),
            )

        anchors: Dict[str, XZ] = {}
        maybe = _closest_to_mid(north_cells, _side_midpoint("N"))
        if maybe is not None:
            anchors["N"] = maybe
        maybe = _closest_to_mid(south_cells, _side_midpoint("S"))
        if maybe is not None:
            anchors["S"] = maybe
        maybe = _closest_to_mid(west_cells, _side_midpoint("W"))
        if maybe is not None:
            anchors["W"] = maybe
        maybe = _closest_to_mid(east_cells, _side_midpoint("E"))
        if maybe is not None:
            anchors["E"] = maybe

        if anchors:
            dx = tx - centre_x
            dz = tz - centre_z

            preferred: List[str] = []
            if abs(dx) >= abs(dz):
                preferred.append("E" if dx >= 0 else "W")
                preferred.append("S" if dz >= 0 else "N")
            else:
                preferred.append("S" if dz >= 0 else "N")
                preferred.append("E" if dx >= 0 else "W")

            for tag in ("N", "S", "E", "W"):
                if tag not in preferred:
                    preferred.append(tag)

            for tag in preferred:
                if tag in anchors:
                    ax, az = anchors[tag]
                    logger.debug(
                        "[connect] _pick_region_entry: site %d role=%s using side %s anchor %s toward=%s",
                        site_idx,
                        role,
                        tag,
                        (ax, az),
                        toward_xz,
                    )
                    return int(ax), int(az)

    edge_cells: List[XZ] = []
    inner_cells: List[XZ] = []
    for (x, z) in region.road_cells:
        on_outer_ring = (
            x == min_x
            or x == max_x
            or z == min_z
            or z == max_z
        )
        if on_outer_ring:
            edge_cells.append((x, z))
        else:
            inner_cells.append((x, z))

    candidates = edge_cells if edge_cells else inner_cells
    if not candidates:
        logger.debug(
            "[connect] _pick_region_entry: site %d region had no candidate road cells; "
            "falling back to site centre",
            site_idx,
        )
        return _site_center(plan, site_idx)

    def manhattan_to_target(cell: XZ) -> int:
        x, z = cell
        return abs(x - tx) + abs(z - tz)

    best = min(candidates, key=manhattan_to_target)
    return int(best[0]), int(best[1])


def _choose_block_from_mix(rng: np.random.Generator, main: bool) -> str:
    mix = MAIN_ROAD_MIX if main else AUX_ROAD_MIX
    blocks = list(mix.keys())
    weights = np.array(list(mix.values()), dtype=float)
    weights = weights / weights.sum()
    return str(rng.choice(blocks, p=weights))


def _classify_edges(plan) -> Tuple[List[Tuple[int, int, str]], List[Tuple[int, int, str]]]:
    trunk_edges: List[Tuple[int, int, str]] = []
    aux_edges: List[Tuple[int, int, str]] = []
    seen_pairs: set[Tuple[int, int]] = set()

    for (u, v, kind) in getattr(plan, "edges", []):
        if u == v:
            continue
        a, b = int(u), int(v)
        if a > b:
            a, b = b, a
        if (a, b) in seen_pairs:
            continue
        seen_pairs.add((a, b))

        ru = getattr(plan.sites[a], "role", "").lower()
        rv = getattr(plan.sites[b], "role", "").lower()
        roles = {ru, rv}
        is_trunk = roles.issubset({"hub", "shelter"})
        if is_trunk:
            trunk_edges.append((a, b, kind))
        else:
            aux_edges.append((a, b, kind))

    logger.debug(
        "[connect] _classify_edges: %d trunk edge(s), %d aux edge(s) from %d total planner edges",
        len(trunk_edges),
        len(aux_edges),
        len(getattr(plan, "edges", [])),
    )
    return trunk_edges, aux_edges


def _step_direction(path: List[XZ], idx: int) -> XZ:
    n = len(path)
    if n <= 1:
        return (1, 0)

    x, z = path[idx]
    if idx > 0:
        px, pz = path[idx - 1]
        dx, dz = x - px, z - pz
        if dx != 0 or dz != 0:
            return (int(np.sign(dx)), int(np.sign(dz)))
    if idx + 1 < n:
        nx, nz = path[idx + 1]
        dx, dz = nx - x, nz - z
        if dx != 0 or dz != 0:
            return (int(np.sign(dx)), int(np.sign(dz)))
    return (1, 0)


def _straighten_water_segments(ctx: GenerationContext, path_xz: List[XZ]) -> List[XZ]:
    if not path_xz:
        return []

    n = len(path_xz)
    water_mask = [ctx.is_water(x, z) for (x, z) in path_xz]
    out: List[XZ] = []
    i = 0

    def line_between(a: XZ, b: XZ) -> List[XZ]:
        ax, az = a
        bx, bz = b
        dx = bx - ax
        dz = bz - az
        line: List[XZ] = []

        if dx == 0 and dz == 0:
            return [a]

        if dx == 0:
            step_z = 1 if dz > 0 else -1
            z = az
            line.append((ax, z))
            while z != bz:
                z += step_z
                line.append((ax, z))
            return line
        if dz == 0:
            step_x = 1 if dx > 0 else -1
            x = ax
            line.append((x, az))
            while x != bx:
                x += step_x
                line.append((x, az))
            return line

        if abs(dx) == abs(dz):
            step_x = 1 if dx > 0 else -1
            step_z = 1 if dz > 0 else -1
            x, z = ax, az
            line.append((x, z))
            while (x, z) != (bx, bz):
                x += step_x
                z += step_z
                line.append((x, z))
            return line

        if abs(dx) >= abs(dz):
            step_x = 1 if dx > 0 else -1
            x = ax
            z = az
            line.append((x, z))
            while x != bx:
                x += step_x
                line.append((x, z))
            step_z = 1 if dz > 0 else -1
            while z != bz:
                z += step_z
                line.append((bx, z))
        else:
            step_z = 1 if dz > 0 else -1
            x = ax
            z = az
            line.append((x, z))
            while z != bz:
                z += step_z
                line.append((x, z))
            step_x = 1 if dx > 0 else -1
            while x != bx:
                x += step_x
                line.append((x, bz))
        return line

    while i < n:
        if not water_mask[i]:
            out.append(path_xz[i])
            i += 1
            continue

        s = i
        while i < n and water_mask[i]:
            i += 1
        e = i - 1

        start = path_xz[s]
        end = path_xz[e]
        segment = line_between(start, end)
        for p in segment:
            if out and out[-1] == p:
                continue
            out.append(p)

    return out


def _compute_bridge_levels(
    ctx: GenerationContext,
    path_xz: List[XZ],
    main: bool,
) -> Dict[XZ, int]:
    n = len(path_xz)
    if n == 0:
        return {}

    water_mask = [ctx.is_water(x, z) for (x, z) in path_xz]
    levels: Dict[XZ, int] = {}
    i = 0

    while i < n:
        if not water_mask[i]:
            i += 1
            continue

        s = i
        while i < n and water_mask[i]:
            i += 1
        e = i - 1

        run_len = e - s + 1

        samples: List[int] = []
        if s > 0:
            ex, ez = path_xz[s - 1]
            h = ctx.height_at(ex, ez)
            if h is not None:
                samples.append(int(h))
        if e + 1 < n:
            ex, ez = path_xz[e + 1]
            h = ctx.height_at(ex, ez)
            if h is not None:
                samples.append(int(h))

        if not samples:
            wx, wz = path_xz[s]
            h = ctx.height_at(wx, wz) or 0
            samples.append(int(h) + 1)

        base_level = max(samples)
        run_levels: List[int] = [base_level] * run_len
        if main and run_len >= BRIDGE_ARCH_MIN_LEN and BRIDGE_ARCH_MAX_RISE > 0:
            centre = (run_len - 1) / 2.0
            half = max(centre, 1.0)
            for k in range(run_len):
                rel = abs(k - centre) / half
                peak = 1.0 - rel
                rise = int(round(peak * BRIDGE_ARCH_MAX_RISE))
                run_levels[k] = base_level + max(0, rise)

        for k in range(run_len):
            cell = path_xz[s + k]
            levels[cell] = run_levels[k]

    return levels


def _find_steep_runs(
    ctx: GenerationContext,
    path_xz: List[XZ],
    min_len: int = 4,
) -> List[List[XZ]]:
    runs: List[List[XZ]] = []
    current: List[XZ] = []

    for p in path_xz:
        x, z = p
        if ctx.is_steep(x, z):
            current.append(p)
        else:
            if len(current) >= min_len:
                runs.append(current[:])
            current = []
    if len(current) >= min_len:
        runs.append(current)

    return runs


def _carve_supports(
    ctx: GenerationContext,
    px: int,
    pz: int,
    deck_y: int,
    support_block: str,
) -> None:
    if not support_block:
        return
    if not ctx.in_bounds(px, pz):
        return

    ground_y = ctx.height_at(px, pz)
    if ground_y is None or ground_y >= deck_y:
        return

    world, gv, dim = ctx.world, ctx.gv, ctx.dimension
    for sy in range(deck_y - 1, ground_y - 1, -1):
        set_block(world, gv, dim, px, sy, pz, support_block)


def _snap_to_existing_main(
    path_xz: List[XZ],
    main_cells: set[XZ],
) -> List[XZ]:
    if not path_xz or not main_cells:
        return path_xz

    snapped: List[XZ] = []
    for (x, z) in path_xz:
        snapped_cell: XZ | None = None
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                if dx == 0 and dz == 0:
                    continue
                key = (x + dx, z + dz)
                if key in main_cells:
                    snapped_cell = key
                    break
            if snapped_cell is not None:
                break
        snapped.append(snapped_cell or (x, z))
    return snapped


def _line4(a: XZ, b: XZ):
    ax, az = a
    bx, bz = b
    x, z = ax, az
    yield (x, z)
    while (x, z) != (bx, bz):
        dx = bx - x
        dz = bz - z
        if abs(dx) >= abs(dz) and dx != 0:
            x += 1 if dx > 0 else -1
        elif dz != 0:
            z += 1 if dz > 0 else -1
        else:
            break
        yield (x, z)


def _dry_line(ctx: GenerationContext, a: XZ, b: XZ) -> bool:
    for (x, z) in _line4(a, b):
        if ctx.is_water(x, z):
            return False
    return True


def _choose_dry_main_merge_target(
    ctx: GenerationContext,
    start: XZ,
    main_cells: set[XZ],
    max_radius: int = 32,
) -> XZ | None:
    if not main_cells:
        return None

    sx, sz = start
    best: XZ | None = None
    best_d = 10**9

    for (mx, mz) in main_cells:
        d = abs(mx - sx) + abs(mz - sz)
        if d > max_radius or d >= best_d:
            continue
        if not _dry_line(ctx, start, (mx, mz)):
            continue
        best = (mx, mz)
        best_d = d

    return best


def _carve_path(
    state: _ConnectorState,
    path: List[Tuple[int, int, int]],
    main: bool,
) -> List[Tuple[int, int]]:
    ctx = state.ctx
    world, gv, dim = state.world, state.gv, state.dim
    rng = state.rng
    road_kind_at = state.road_kind_at
    main_cells = state.main_cells
    cell_hits = state.cell_hits

    if not path:
        logger.debug("[connect] _carve_path: empty path (main=%s); nothing to carve", main)
        return []

    kind_label = "main" if main else "aux"
    lateral_offsets = state.main_offsets if main else state.aux_offsets

    path_xz: List[XZ] = [(int(x), int(z)) for (x, _, z) in path]
    path_xz = _straighten_water_segments(ctx, path_xz)
    path_xz = _snap_to_existing_main(path_xz, main_cells)

    bridge_levels = _compute_bridge_levels(ctx, path_xz, main=main)

    steep_runs = _find_steep_runs(ctx, path_xz)
    if steep_runs:
        logger.debug(
            "[connect] _carve_path: main=%s has %d steep run(s) "
            "(candidates for overland bridges/stairs)",
            main,
            len(steep_runs),
        )

    logger.debug(
        "[connect] _carve_path: main=%s, len(path)=%d, len(path_xz)=%d, water_cells=%d",
        main,
        len(path),
        len(path_xz),
        len(bridge_levels),
    )

    seg_cells: List[Tuple[int, int]] = []

    for step_idx, (x, z) in enumerate(path_xz):
        dir_dx, dir_dz = _step_direction(path_xz, step_idx)
        lat_dx, lat_dz = -dir_dz, dir_dx
        if lat_dx == 0 and lat_dz == 0:
            lat_dx, lat_dz = 0, 1

        if main and CONNECT_TORCH_STEP > 0 and (step_idx % CONNECT_TORCH_STEP == 0):
            max_off = max(abs(o) for o in lateral_offsets)
            torch_offset = max_off + 1
            torch_x = x + lat_dx * torch_offset
            torch_z = z + lat_dz * torch_offset
            if ctx.in_bounds(torch_x, torch_z):
                ty = ctx.height_at(torch_x, torch_z)
                if ty is not None:
                    clear_column(world, gv, dim, torch_x, torch_z, ty + 1, ty + 2)
                    set_block(world, gv, dim, torch_x, ty + 1, torch_z, TORCH_BLOCK)

        center_key = (x, z)
        center_is_water = center_key in bridge_levels

        if main and center_is_water:
            deck_y = bridge_levels[center_key]

            for off in state.main_offsets:
                px = x + lat_dx * off
                pz = z + lat_dz * off
                if not ctx.in_bounds(px, pz):
                    continue

                key = (px, pz)
                prev_kind = road_kind_at.get(key)
                if prev_kind == "main":
                    continue

                clear_column(world, gv, dim, px, pz, deck_y + 1, deck_y + 6)
                set_block(world, gv, dim, px, deck_y, pz, MAIN_BRIDGE_DECK_BLOCK)

                _carve_supports(ctx, px, pz, deck_y, MAIN_BRIDGE_SUPPORT_BLOCK)

                road_kind_at[key] = kind_label
                main_cells.add(key)
                seg_cells.append((px, pz))
                cell_hits[key] = cell_hits.get(key, 0) + 1

            radius = max(abs(o) for o in state.main_offsets)
            for off in (-radius - 1, radius + 1):
                px = x + lat_dx * off
                pz = z + lat_dz * off
                if not ctx.in_bounds(px, pz):
                    continue
                clear_column(world, gv, dim, px, pz, deck_y + 1, deck_y + 2)
                set_block(world, gv, dim, px, deck_y + 1, pz, MAIN_BRIDGE_WALL_BLOCK)
            continue

        if (not main) and center_is_water:
            deck_y = bridge_levels[center_key]

            for off in state.aux_offsets:
                px = x + lat_dx * off
                pz = z + lat_dz * off
                if not ctx.in_bounds(px, pz):
                    continue

                key = (px, pz)
                prev_kind = road_kind_at.get(key)
                if prev_kind == "main":
                    continue

                clear_column(world, gv, dim, px, pz, deck_y + 1, deck_y + 6)
                set_block(world, gv, dim, px, deck_y, pz, AUX_BRIDGE_DECK_BLOCK)

                _carve_supports(ctx, px, pz, deck_y, AUX_BRIDGE_SUPPORT_BLOCK)

                road_kind_at[key] = kind_label
                seg_cells.append((px, pz))
                cell_hits[key] = cell_hits.get(key, 0) + 1

            radius = max(abs(o) for o in state.aux_offsets)
            edge_offsets = {-radius, radius}
            for off in edge_offsets:
                px = x + lat_dx * off
                pz = z + lat_dz * off
                if not ctx.in_bounds(px, pz):
                    continue
                clear_column(world, gv, dim, px, pz, deck_y + 1, deck_y + 2)
                set_block(world, gv, dim, px, deck_y + 1, pz, AUX_BRIDGE_SUPPORT_BLOCK)
            continue

        for off in lateral_offsets:
            px = x + lat_dx * off
            pz = z + lat_dz * off
            if not ctx.in_bounds(px, pz):
                continue

            key = (px, pz)
            prev_kind = road_kind_at.get(key)
            if prev_kind == "main" and not main:
                continue

            if (x, z) in bridge_levels:
                h = bridge_levels[(x, z)]
                if main:
                    block_id = MAIN_BRIDGE_DECK_BLOCK
                    support_block = MAIN_BRIDGE_SUPPORT_BLOCK
                else:
                    block_id = AUX_BRIDGE_DECK_BLOCK
                    support_block = AUX_BRIDGE_SUPPORT_BLOCK
            else:
                h = ctx.height_at(px, pz)
                if h is None:
                    continue
                block_id = _choose_block_from_mix(rng, main)
                support_block = ""

            clear_column(world, gv, dim, px, pz, h + 1, h + 6)
            set_block(world, gv, dim, px, h, pz, block_id)

            if (x, z) in bridge_levels and support_block:
                _carve_supports(ctx, px, pz, h, support_block)

            road_kind_at[key] = kind_label
            if main:
                main_cells.add(key)
            seg_cells.append((px, pz))
            cell_hits[key] = cell_hits.get(key, 0) + 1

    logger.debug(
        "[connect] _carve_path: main=%s, produced %d cell(s)",
        main,
        len(seg_cells),
    )
    return seg_cells


def _find_nearest_main_cell(
    main_cells: set[XZ],
    origin: XZ,
    max_radius: int = 64,
) -> XZ | None:
    if not main_cells:
        return None
    ox, oz = origin
    for r in range(max_radius + 1):
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                px, pz = ox + dx, oz + dz
                if (px, pz) in main_cells:
                    return (px, pz)
    return None


def _snap_goal_to_town_edge(
    plan,
    regions: List[BuildRegion],
    regions_by_site: Dict[int, BuildRegion],
    start_xz: XZ,
    goal_xz: XZ,
) -> XZ:
    gx, gz = goal_xz
    for region in regions:
        role = (getattr(region, "role", "") or "").lower()
        if role not in {"hub", "shelter"}:
            continue
        bx1, bz1, bx2, bz2 = region.bbox
        if bx1 <= gx <= bx2 and bz1 <= gz <= bz2:
            return _pick_region_entry(plan, regions_by_site, region.site_index, start_xz)
    return goal_xz


def _build_site_graph(num_sites: int, edges: List[Tuple[int, int, bool]]) -> Dict[int, List[int]]:
    adj: Dict[int, set[int]] = {i: set() for i in range(num_sites)}
    for u, v, _is_main in edges:
        if 0 <= u < num_sites and 0 <= v < num_sites and u != v:
            adj[u].add(v)
            adj[v].add(u)
    return {i: list(neigh) for i, neigh in adj.items()}


def _connected_components(graph: Dict[int, List[int]]) -> List[List[int]]:
    visited: set[int] = set()
    comps: List[List[int]] = []

    for start in graph.keys():
        if start in visited:
            continue
        stack = [start]
        comp: List[int] = []
        visited.add(start)
        while stack:
            u = stack.pop()
            comp.append(u)
            for v in graph[u]:
                if v not in visited:
                    visited.add(v)
                    stack.append(v)
        comps.append(comp)
    return comps


def _connect_edge(
    state: _ConnectorState,
    u: int,
    v: int,
    main: bool,
) -> None:
    """Connect two planner sites with a main or aux connector."""
    plan = state.plan
    ctx = state.ctx

    ux, uz = _site_center(plan, u)
    vx, vz = _site_center(plan, v)

    if main:
        src_centre = (ux, uz)
        dst_centre = (vx, vz)

        start_xz = _pick_region_entry(plan, state.regions_by_site, u, dst_centre)
        goal_xz = _pick_region_entry(plan, state.regions_by_site, v, src_centre)
    else:
        role_u = getattr(plan.sites[u], "role", "").lower()
        role_v = getattr(plan.sites[v], "role", "").lower()
        providers = {"materials", "sustenance", "defense", "trade"}

        provider_idx = u
        anchor_idx = v
        if role_u in {"hub", "shelter"} and role_v in providers:
            provider_idx, anchor_idx = v, u
        elif role_v in {"hub", "shelter"} and role_u in providers:
            provider_idx, anchor_idx = u, v

        ax, az = _site_center(plan, anchor_idx)
        px, pz = _site_center(plan, provider_idx)

        start_xz = _pick_region_entry(plan, state.regions_by_site, provider_idx, (ax, az))

        adjacent_main = _find_nearest_main_cell(state.main_cells, start_xz, max_radius=2)
        if adjacent_main is not None and (
            abs(adjacent_main[0] - start_xz[0]) <= 1
            and abs(adjacent_main[1] - start_xz[1]) <= 1
        ):
            logger.debug(
                "[connect] _connect_edge: AUX edge (%d -> %d) skipped; provider already on/next to main at %s",
                u,
                v,
                adjacent_main,
            )
            return

        dry_merge = _choose_dry_main_merge_target(ctx, start_xz, state.main_cells)
        if dry_merge is not None:
            goal_xz = dry_merge
        else:
            merge_target = _find_nearest_main_cell(state.main_cells, start_xz)
            if merge_target is not None:
                goal_xz = merge_target
            else:
                goal_xz = _pick_region_entry(
                    plan, state.regions_by_site, anchor_idx, (px, pz)
                )

        goal_xz = _snap_goal_to_town_edge(plan, state.regions, state.regions_by_site, start_xz, goal_xz)

    logger.debug(
        "[connect] _connect_edge: %s edge (%d -> %d) start=%s goal=%s",
        "TRUNK" if main else "AUX",
        u,
        v,
        start_xz,
        goal_xz,
    )

    path = pathfind(ctx, start_xz, goal_xz, road_mask=state.road_kind_at)
    if not path:
        logger.warning(
            "[connect] _connect_edge: pathfind failed for edge (%d -> %d) main=%s",
            u,
            v,
            main,
        )
        return

    logger.debug(
        "[connect] _connect_edge: pathfind succeeded for edge (%d -> %d) main=%s, path_len=%d",
        u,
        v,
        main,
        len(path),
    )

    cells = _carve_path(state, path, main=main)
    if cells:
        state.segments.append(RoadSegment(cells=cells, kind="main" if main else "aux"))
        state.built_edges.append((u, v, main))
    else:
        logger.warning(
            "[connect] _connect_edge: carved 0 cells for edge (%d -> %d) main=%s",
            u,
            v,
            main,
        )


def _force_connect_components(state: _ConnectorState) -> None:
    """Ensure the planner site graph is fully connected via MAIN connectors."""
    plan = state.plan
    num_sites = len(getattr(plan, "sites", []))
    if num_sites == 0:
        return
    if not state.built_edges:
        return

    graph = _build_site_graph(num_sites, state.built_edges)
    comps = _connected_components(graph)

    if len(comps) <= 1:
        logger.debug(
            "[connect] _force_connect_components: site graph already connected (%d site(s))",
            num_sites,
        )
        return

    logger.info(
        "[connect] _force_connect_components: detected %d disconnected site component(s)",
        len(comps),
    )

    hub_indices = [
        i for i, s in enumerate(getattr(plan, "sites", []))
        if getattr(s, "role", "").lower() == "hub"
    ]

    main_comp: List[int] | None = None
    other_comps: List[List[int]] = []

    if hub_indices:
        hub_site = hub_indices[0]
        for comp in comps:
            if hub_site in comp:
                main_comp = comp
            else:
                other_comps.append(comp)
    else:
        comps_sorted = sorted(comps, key=len, reverse=True)
        main_comp = comps_sorted[0]
        other_comps = comps_sorted[1:]

    if not main_comp:
        return

    main_set = set(main_comp)
    for comp in other_comps:
        best_pair: Tuple[int, int] | None = None
        best_dist2 = float("inf")

        for u in comp:
            ux, uz = _site_center(plan, u)
            for v in main_set:
                vx, vz = _site_center(plan, v)
                d2 = (ux - vx) ** 2 + (uz - vz) ** 2
                if d2 < best_dist2:
                    best_dist2 = d2
                    best_pair = (u, v)

        if best_pair is None:
            continue

        u, v = best_pair
        logger.info(
            "[connect] _force_connect_components: stitching component via MAIN (%d ↔ %d), d2=%d",
            u,
            v,
            best_dist2,
        )
        _connect_edge(state, u, v, main=True)
        main_set.update(comp)


def _town_touches_main(region: BuildRegion, main_cells: set[XZ]) -> bool:
    if not region.road_cells:
        return False
    for (x, z) in region.road_cells:
        for dx, dz in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, z + dz) in main_cells:
                return True
    return False


def _ensure_town_connections(state: _ConnectorState) -> None:
    plan = state.plan
    ctx = state.ctx
    regions = state.regions

    main_cells_global = list(state.main_cells)
    town_roles = {"hub", "shelter"}

    for region in regions:
        role_norm = (getattr(region, "role", "") or "").lower()
        if role_norm not in town_roles:
            continue

        site = plan.sites[region.site_index]
        if getattr(site, "isolated", False):
            continue

        if _town_touches_main(region, state.main_cells):
            continue

        if not main_cells_global:
            continue

        centre_x, centre_z = region.center_xz

        best_cell = min(
            main_cells_global,
            key=lambda c: (c[0] - centre_x) ** 2 + (c[1] - centre_z) ** 2,
        )

        if region.road_cells:
            start_xz = _pick_region_entry(plan, state.regions_by_site, region.site_index, best_cell)
        else:
            start_xz = _site_center(plan, region.site_index)

        logger.debug(
            "[connect] ensure-town-connection: site=%d role=%s start=%s → main=%s",
            region.site_index,
            role_norm,
            start_xz,
            best_cell,
        )
        path = pathfind(ctx, start_xz, best_cell, road_mask=state.road_kind_at)
        if not path:
            logger.warning(
                "[connect] ensure-town-connection: pathfind failed for site %d (%s)",
                region.site_index,
                role_norm,
            )
            continue
        cells = _carve_path(state, path, main=True)
        if cells:
            state.segments.append(RoadSegment(cells=cells, kind="main"))


def _attach_aux_to_main_spurs(state: _ConnectorState) -> None:
    ctx = state.ctx
    world, gv, dim = state.world, state.gv, state.dim
    rng = state.rng
    road_kind_at = state.road_kind_at

    for (x, z), kind in list(road_kind_at.items()):
        if kind != "aux":
            continue
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            mid = (x + dx, z + dz)
            far = (x + 2 * dx, z + 2 * dz)
            if road_kind_at.get(mid) is not None:
                continue
            if road_kind_at.get(far) != "main":
                continue
            mx, mz = mid
            if not ctx.in_bounds(mx, mz):
                continue
            h = ctx.height_at(mx, mz)
            if h is None:
                continue
            h = int(h)
            clear_column(world, gv, dim, mx, mz, h + 1, h + 6)
            block_id = _choose_block_from_mix(rng, main=False)
            set_block(world, gv, dim, mx, h, mz, block_id)
            road_kind_at[mid] = "aux"
            state.segments.append(RoadSegment(cells=[mid], kind="aux"))


def build_connectors(ctx: GenerationContext, regions: List[BuildRegion]) -> List[RoadSegment]:
    plan = ctx.plan

    logger.info(
        "[connect] build_connectors: %d region(s), %d site(s), %d planner edge(s)",
        len(regions),
        len(getattr(plan, "sites", [])),
        len(getattr(plan, "edges", [])),
    )

    base_seed = int(ctx.cfg.get("seed", 0))
    rng = np.random.default_rng(base_seed + 9918)

    regions_by_site: Dict[int, BuildRegion] = {
        int(r.site_index): r for r in regions
    }

    trunk_edges, aux_edges = _classify_edges(plan)

    logger.debug(
        "[connect] Regions by site (up to 8): %s",
        {sid: r.bbox for sid, r in list(regions_by_site.items())[:8]},
    )
    logger.debug(
        "[connect] Trunk edges (up to 8): %s",
        trunk_edges[:8],
    )
    logger.debug(
        "[connect] Aux edges (up to 8): %s",
        aux_edges[:8],
    )

    base_width = int(ctx.cfg.get("connector_width", 3))
    main_width = max(3, base_width)
    aux_width = max(2, main_width - 1)

    main_offsets = lateral_offsets(main_width)
    aux_offsets = lateral_offsets(aux_width)

    state = _ConnectorState(
        ctx=ctx,
        regions=regions,
        regions_by_site=regions_by_site,
        rng=rng,
        main_offsets=main_offsets,
        aux_offsets=aux_offsets,
    )

    for u, v, _kind in trunk_edges:
        _connect_edge(state, u, v, main=True)

    for u, v, _kind in aux_edges:
        _connect_edge(state, u, v, main=False)

    _force_connect_components(state)

    _ensure_town_connections(state)

    _attach_aux_to_main_spurs(state)

    junction_cells = [cell for (cell, hits) in state.cell_hits.items() if hits > 1]
    if junction_cells:
        logger.debug(
            "[connect] build_connectors: %d junction candidate cell(s) detected",
            len(junction_cells),
        )

    logger.info(
        "[connect] build_connectors finished: %d RoadSegment(s) total",
        len(state.segments),
    )
    return state.segments
