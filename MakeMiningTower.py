from amulet.api.selection import SelectionGroup
from GrammarBox           import BoundingBox
from MCSplitGrammar       import (
    rule, split, void, fill,
    start_symbol, Dimension, clearrules,
)

clearrules(__file__)

AIR_MATERIAL       = "minecraft:air"
COBBLE_MATERIAL    = "minecraft:cobblestone"
LOG_Y_MATERIAL     = "minecraft:oak_log[axis=y]"
PLANKS_MATERIAL    = "minecraft:oak_planks"
GLASS_MATERIAL     = "minecraft:glass"
GLOWSTONE_MATERIAL = "minecraft:glowstone"

MIN_X, MIN_Y, MIN_Z = 5, 8, 5


@rule
def tower_start():
    if Dimension.X < MIN_X or Dimension.Y < MIN_Y or Dimension.Z < MIN_Z:
        print(f"Tower: selection too small. Requires min {MIN_X}x{MIN_Y}x{MIN_Z}.")
        void()
        return
    with split(Dimension.X, [MIN_X, -1]):
        with split(Dimension.Y, [MIN_Y, -1]):
            with split(Dimension.Z, [MIN_Z, -1]):
                _tower_stack()
                void()
            void()
        void()


@rule
def _tower_stack():
    with split(Dimension.Y, [1, 4, 3]):
        fill(COBBLE_MATERIAL)
        _shaft_body()
        _observation_deck()


@rule
def _shaft_body():
    with split(Dimension.X, [1, 3, 1]):
        void()
        _shaft_core_z()
        void()


@rule
def _shaft_core_z():
    with split(Dimension.Z, [1, 3, 1]):
        void()
        _shaft_cross_section()
        void()


@rule
def _shaft_cross_section():
    with split(Dimension.X, [1, 1, 1]):
        _shaft_wall()
        _shaft_centre_z()
        _shaft_wall()


@rule
def _shaft_wall():
    with split(Dimension.Z, [1, 1, 1]):
        fill(LOG_Y_MATERIAL)
        fill(COBBLE_MATERIAL)
        fill(LOG_Y_MATERIAL)


@rule
def _shaft_centre_z():
    with split(Dimension.Z, [1, 1, 1]):
        fill(COBBLE_MATERIAL)
        fill(AIR_MATERIAL)
        fill(COBBLE_MATERIAL)


@rule
def _observation_deck():
    with split(Dimension.Y, [1, 1, 1]):
        fill(PLANKS_MATERIAL)
        _deck_walls()
        _deck_roof()


@rule
def _deck_walls():
    with split(Dimension.X, [1, 3, 1]):
        fill(GLASS_MATERIAL)
        with split(Dimension.Z, [1, 3, 1]):
            fill(GLASS_MATERIAL)
            fill(AIR_MATERIAL)
            fill(GLASS_MATERIAL)
        fill(GLASS_MATERIAL)


@rule
def _deck_roof():
    with split(Dimension.X, [1, 3, 1]):
        fill(COBBLE_MATERIAL)
        with split(Dimension.Z, [1, 3, 1]):
            fill(COBBLE_MATERIAL)
            fill(GLOWSTONE_MATERIAL)
            fill(COBBLE_MATERIAL)
        fill(COBBLE_MATERIAL)


def build_tower(world, dimension, bounding_box: BoundingBox, options: dict):
    sc = start_symbol(bounding_box, world, dimension)
    if sc is not None:
        tower_start()


def performOperation(world, dimension, selection_group: SelectionGroup, options: dict):
    if len(selection_group.selection_boxes) != 1:
        print("Please select exactly one box.")
        return
    sel = selection_group.selection_boxes[0]
    box = BoundingBox(sel.min, sel.shape)
    build_tower(world, dimension, box, options)


export = {
    "name": "Gen: Mining Tower (5x8x5)",
    "operation": performOperation,
}