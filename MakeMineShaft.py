from amulet.api.selection import SelectionGroup
from GrammarBox           import BoundingBox
from MCSplitGrammar       import (
    rule, split, void, fill,
    start_symbol, Dimension, clearrules,
)

clearrules(__file__)

AIR_MATERIAL     = "minecraft:air"
COBBLE_MATERIAL  = "minecraft:cobblestone"
LOG_Y_MATERIAL   = "minecraft:oak_log[axis=y]"
LOG_X_MATERIAL   = "minecraft:oak_log[axis=x]"
LADDER_MATERIAL  = "minecraft:ladder[facing=south]"
TORCH_MATERIAL   = "minecraft:wall_torch[facing=south]"

MIN_X, MIN_Y, MIN_Z = 4, 10, 4


@rule
def shaft_start():
    if Dimension.X < MIN_X or Dimension.Y < MIN_Y or Dimension.Z < MIN_Z:
        print(f"Shaft: selection too small. Requires min {MIN_X}x{MIN_Y}x{MIN_Z}.")
        void()
        return
    with split(Dimension.X, [MIN_X, -1]):
        with split(Dimension.Y, [MIN_Y, -1]):
            with split(Dimension.Z, [MIN_Z, -1]):
                _shaft_layout()
                void()
            void()
        void()


@rule
def _shaft_layout():
    with split(Dimension.Y, [5, 5]):
        _segment_plain()
        _segment_detailed()


@rule
def _segment_plain():
    _hollow_tube()


@rule
def _segment_detailed():
    with split(Dimension.Y, [4, 1]):
        _hollow_tube()
        _support_beam_layer()


@rule
def _hollow_tube():
    with split(Dimension.X, [1, 2, 1]):
        _side_wall()
        _centre_column()
        _side_wall()


@rule
def _side_wall():
    with split(Dimension.Z, [1, 2, 1]):
        fill(LOG_Y_MATERIAL)
        fill(COBBLE_MATERIAL)
        fill(LOG_Y_MATERIAL)


@rule
def _centre_column():
    with split(Dimension.Z, [1, 2, 1]):
        fill(COBBLE_MATERIAL)
        _ladder_and_air()
        fill(COBBLE_MATERIAL)


@rule
def _ladder_and_air():
    with split(Dimension.Z, [1, 1]):
        fill(LADDER_MATERIAL)
        fill(AIR_MATERIAL)


@rule
def _support_beam_layer():
    with split(Dimension.X, [1, 2, 1]):
        fill(LOG_Y_MATERIAL)
        _beam_centre()
        fill(LOG_Y_MATERIAL)


@rule
def _beam_centre():
    with split(Dimension.Z, [1, 2, 1]):
        fill(LOG_X_MATERIAL)
        _torch_slot()
        fill(LOG_X_MATERIAL)


@rule
def _torch_slot():
    with split(Dimension.Z, [1, 1]):
        fill("minecraft:wall_torch[facing=south]")
        fill("minecraft:wall_torch[facing=north]")


def build_shaft(world, dimension, bounding_box: BoundingBox, options: dict):
    sc = start_symbol(bounding_box, world, dimension)
    if sc is not None:
        shaft_start()


def performOperation(world, dimension, selection_group: SelectionGroup, options: dict):
    if len(selection_group.selection_boxes) != 1:
        print("Please select exactly one box.")
        return
    sel = selection_group.selection_boxes[0]
    box = BoundingBox(sel.min, sel.shape)
    build_shaft(world, dimension, box, options)


export = {
    "name": "Gen: Mine Shaft (4x10x4)",
    "operation": performOperation,
}