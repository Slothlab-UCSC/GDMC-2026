# SettlementGenerator.py  (top-level Amulet operation driver)
from __future__ import annotations
from typing import Any, Dict
from amulet.api.selection import SelectionGroup
from amulet.api.level import BaseLevel
from amulet.api.data_types import Dimension
from generator.pipeline.operation import run_generation
from generator.pipeline.options import operation_options


def settlement_generator_operation(
    world: BaseLevel,
    dimension: Dimension,
    selection: SelectionGroup,
    options: Dict[str, Any],
):
    return run_generation(world, dimension, selection, options)


export = {
    "name": "Terrain-Aware Settlement Generator",
    "operation": settlement_generator_operation,
    "options": operation_options,
}
