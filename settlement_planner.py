# settlement_planner.py
from __future__ import annotations

from planner.pipeline.operation import PlannerOperation
try:
    from planner.pipeline.options import OPERATION_OPTIONS
    operation_options = OPERATION_OPTIONS
except Exception:
    operation_options = {}

def settlement_planner_operation(world, dimension, selection, options):
    op = PlannerOperation(world, options)
    return op(world, dimension, selection)

export = {
    "name":      "Settlement Planner",
    "operation": settlement_planner_operation,  
    "options":   operation_options,
}
