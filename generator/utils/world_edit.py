from __future__ import annotations

from typing import Any

from amulet.api.block import Block
from amulet.api.level import BaseLevel
from amulet.api.data_types import Dimension

from .constants import AIR_BLOCK


def dimension_id(dimension: Dimension | str | Any) -> str:
    if isinstance(dimension, str):
        return dimension
    try:
        s = str(dimension)
        if s:
            return s
    except Exception:
        pass
    return "minecraft:overworld"


def set_block(
    world: BaseLevel,
    gv: tuple[Any, Any],
    dimension: Dimension | str,
    x: int,
    y: int,
    z: int,
    base_name: str,
) -> None:
    dim_id = dimension_id(dimension)
    world.set_version_block(x, y, z, dim_id, gv, Block("minecraft", base_name))


def clear_column(
    world: BaseLevel,
    gv: tuple[Any, Any],
    dimension: Dimension | str,
    x: int,
    z: int,
    y_min: int,
    y_max_inclusive: int,
) -> None:
    for y in range(int(y_min), int(y_max_inclusive) + 1):
        set_block(world, gv, dimension, x, y, z, AIR_BLOCK)
