from __future__ import annotations

import heapq
import math
from dataclasses import dataclass
from typing import Dict, List, Tuple

from .model import GenerationContext
from ..utils.constants import (
    MAX_PATH_ITERATIONS,
    PATH_WATER_PENALTY,
    PATH_SLOPE_PENALTY_SCALE,
    PATH_STEEP_PENALTY,
    PATH_BIG_STEP_HEIGHT,
    PATH_BIG_STEP_PENALTY_SCALE,
    PATH_ON_ROAD_DISCOUNT,
    PATH_ADJACENT_ROAD_PENALTY,
)


@dataclass(order=True)
class _FrontierEntry:
    priority: float
    cost: float
    coord: Tuple[int, int, int]
    predecessor: "_FrontierEntry | None" = None


def _distance3(a: Tuple[int, int, int], b: Tuple[int, int, int]) -> float:
    dx, dy, dz = (a[0] - b[0]), (a[1] - b[1]), (a[2] - b[2])
    return float(math.sqrt(dx * dx + dy * dy + dz * dz))


def pathfind(
    ctx: GenerationContext,
    start_xz: Tuple[int, int],
    dest_xz: Tuple[int, int],
    *,
    max_iters: int = MAX_PATH_ITERATIONS,
    road_mask: Dict[Tuple[int, int], str] | None = None,
) -> List[Tuple[int, int, int]]:
    (sx, sz) = int(start_xz[0]), int(start_xz[1])
    (tx, tz) = int(dest_xz[0]), int(dest_xz[1])

    sh = ctx.height_at(sx, sz)
    th = ctx.height_at(tx, tz)
    if sh is None or th is None:
        return []

    start = (sx, sh, sz)
    dest = (tx, th, tz)

    start_entry = _FrontierEntry(
        priority=0.0,
        cost=0.0,
        coord=start,
        predecessor=None,
    )
    frontier: List[_FrontierEntry] = [start_entry]
    best_cost: Dict[Tuple[int, int, int], float] = {start: 0.0}

    iters = 0
    while frontier:
        iters += 1
        if iters > max_iters:
            return []

        current = heapq.heappop(frontier)
        (x, y, z) = current.coord

        if (x, z) == (dest[0], dest[2]):
            path: List[Tuple[int, int, int]] = []
            node: _FrontierEntry | None = current
            while node is not None:
                path.append(node.coord)
                node = node.predecessor
            return list(reversed(path))

        for dx, dz in ((0, 1), (0, -1), (-1, 0), (1, 0)):
            nx, nz = x + dx, z + dz
            if not ctx.in_bounds(nx, nz):
                continue

            nh = ctx.height_at(nx, nz)
            if nh is None:
                continue

            dy = nh - y

            base_cost = 1.0
            vertical_penalty = float((y - nh) ** 2)

            is_water = ctx.is_water(nx, nz)
            water_penalty = PATH_WATER_PENALTY if is_water else 0.0

            slope = ctx.slope_at(nx, nz)      
            steep = ctx.is_steep(nx, nz)

            slope_penalty = PATH_SLOPE_PENALTY_SCALE * float(slope)
            steep_penalty = PATH_STEEP_PENALTY if steep else 0.0

            big_step_penalty = 0.0
            if abs(dy) > PATH_BIG_STEP_HEIGHT:
                big_step_penalty = PATH_BIG_STEP_PENALTY_SCALE * (
                    abs(dy) - PATH_BIG_STEP_HEIGHT
                )

            step_cost = (
                base_cost
                + vertical_penalty
                + water_penalty
                + slope_penalty
                + steep_penalty
                + big_step_penalty
            )

            if road_mask is not None:
                key = (nx, nz)
                if key in road_mask:
                    factor = max(0.1, 1.0 - float(PATH_ON_ROAD_DISCOUNT))
                    step_cost *= factor
                else:
                    for ax, az in ((nx + 1, nz), (nx - 1, nz), (nx, nz + 1), (nx, nz - 1)):
                        if (ax, az) in road_mask:
                            step_cost += float(PATH_ADJACENT_ROAD_PENALTY)
                            break

            new_cost = current.cost + float(step_cost)
            new_coord = (nx, nh, nz)

            if new_coord in best_cost and new_cost >= best_cost[new_coord]:
                continue

            best_cost[new_coord] = new_cost
            h = _distance3(new_coord, dest)
            entry = _FrontierEntry(
                priority=new_cost + h,
                cost=new_cost,
                coord=new_coord,
                predecessor=current,
            )
            heapq.heappush(frontier, entry)

    # No path found.
    return []
