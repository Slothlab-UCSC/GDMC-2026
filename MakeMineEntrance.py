from amulet.api.selection import SelectionGroup
from GrammarBox           import BoundingBox
from MCSplitGrammar       import (
    rule, split, void, fill,
    start_symbol, Dimension, clearrules,
)

clearrules(__file__)

AIR_MATERIAL       = "minecraft:air"
COBBLE_MATERIAL    = "minecraft:cobblestone"
STONE_MATERIAL     = "minecraft:stone"
GLOWSTONE_MATERIAL = "minecraft:glowstone"
LOG_Y_MATERIAL     = "minecraft:oak_log[axis=y]"
LOG_X_MATERIAL     = "minecraft:oak_log[axis=x]"

MIN_X, MIN_Y, MIN_Z = 6, 5, 7


@rule
def entrance_start():
    if Dimension.X < MIN_X or Dimension.Y < MIN_Y or Dimension.Z < MIN_Z:
        print(f"Entrance: selection too small. Requires min {MIN_X}x{MIN_Y}x{MIN_Z}.")
        void()
        return
    with split(Dimension.X, [MIN_X, -1]):
        with split(Dimension.Y, [MIN_Y, -1]):
            with split(Dimension.Z, [MIN_Z, -1]):
                _structure_layout()
                void()
            void()
        void()


@rule
def _structure_layout():
    with split(Dimension.Y, [1, 4]):
        _entrance_floor()
        _upper_structure()


@rule
def _entrance_floor():
    with split(Dimension.X, [1, 1, 2, 1, 1]):
        fill(STONE_MATERIAL)
        fill(STONE_MATERIAL)
        _floor_tunnel_zstrip()
        fill(STONE_MATERIAL)
        fill(STONE_MATERIAL)


@rule
def _floor_tunnel_zstrip():
    with split(Dimension.Z, [1, 5, 1]):
        fill(STONE_MATERIAL)
        fill(AIR_MATERIAL)
        fill(STONE_MATERIAL)


@rule
def _upper_structure():
    with split(Dimension.Z, [1, 5, 1]):
        _facade_layer()
        _body()
        _back_wall()


@rule
def _facade_layer():
    with split(Dimension.X, [1, 1, 2, 1, 1]):
        _corner_pillar()
        fill(LOG_Y_MATERIAL)
        _facade_center()
        fill(LOG_Y_MATERIAL)
        _corner_pillar()


@rule
def _corner_pillar():
    with split(Dimension.Y, [2, 2]):
        fill(LOG_Y_MATERIAL)
        void()


@rule
def _facade_center():
    with split(Dimension.Y, [2, 1, 1]):
        fill(AIR_MATERIAL)
        fill(LOG_X_MATERIAL)
        fill(GLOWSTONE_MATERIAL)


@rule
def _body():
    with split(Dimension.X, [1, 1, 2, 1, 1]):
        _shoulder_high()
        fill(COBBLE_MATERIAL)
        _tunnel_air()
        fill(COBBLE_MATERIAL)
        _shoulder_high()


@rule
def _shoulder_high():
    with split(Dimension.Y, [3, 1]):
        fill(COBBLE_MATERIAL)
        void()


@rule
def _tunnel_air():
    with split(Dimension.Y, [2, 2]):
        fill(AIR_MATERIAL)
        fill(COBBLE_MATERIAL)


@rule
def _back_wall():
    with split(Dimension.X, [1, 1, 2, 1, 1]):
        _shoulder_low()
        fill(COBBLE_MATERIAL)
        fill(COBBLE_MATERIAL)
        fill(COBBLE_MATERIAL)
        _shoulder_low()


@rule
def _shoulder_low():
    with split(Dimension.Y, [2, 2]):
        fill(COBBLE_MATERIAL)
        void()


def build_entrance(world, dimension, bounding_box: BoundingBox, options: dict):
    sc = start_symbol(bounding_box, world, dimension)
    if sc is not None:
        entrance_start()


def performOperation(world, dimension, selection_group: SelectionGroup, options: dict):
    if len(selection_group.selection_boxes) != 1:
        print("Please select exactly one box.")
        return
    sel = selection_group.selection_boxes[0]
    box = BoundingBox(sel.min, sel.shape)
    build_entrance(world, dimension, box, options)


export = {
    "name": "Gen: Mine Entrance (6x5x7)",
    "operation": performOperation,
}