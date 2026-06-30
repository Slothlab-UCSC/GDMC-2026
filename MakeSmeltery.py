from amulet.api.selection import SelectionGroup
from GrammarBox           import BoundingBox
from MCSplitGrammar       import (
    rule, split, void, fill,
    start_symbol, Dimension, clearrules,
)

clearrules(__file__)

AIR_MATERIAL        = "minecraft:air"
COBBLE_MATERIAL     = "minecraft:cobblestone"
STONE_MATERIAL      = "minecraft:stone_bricks"
LAVA_MATERIAL       = "minecraft:lava"
IRON_BARS_MATERIAL  = "minecraft:iron_bars"
FURNACE_MATERIAL    = "minecraft:furnace[facing=south]"
ANVIL_MATERIAL      = "minecraft:anvil"
LOG_Y_MATERIAL      = "minecraft:oak_log[axis=y]"
SLAB_MATERIAL       = "minecraft:stone_brick_slab[type=bottom]"

MIN_X, MIN_Y, MIN_Z = 7, 6, 7


@rule
def smeltery_start():
    if Dimension.X < MIN_X or Dimension.Y < MIN_Y or Dimension.Z < MIN_Z:
        print(f"Smeltery: selection too small. Requires min {MIN_X}x{MIN_Y}x{MIN_Z}.")
        void()
        return
    with split(Dimension.X, [MIN_X, -1]):
        with split(Dimension.Y, [MIN_Y, -1]):
            with split(Dimension.Z, [MIN_Z, -1]):
                _smeltery_layout()
                void()
            void()
        void()


@rule
def _smeltery_layout():
    with split(Dimension.Y, [1, 3, 2]):
        fill(STONE_MATERIAL)
        _work_area()
        _chimney_roof()


@rule
def _work_area():
    with split(Dimension.X, [2, 3, 2]):
        _workstation_anvil()
        _central_forge()
        _workstation_counter()


@rule
def _central_forge():
    with split(Dimension.Z, [2, 3, 2]):
        void()
        with split(Dimension.X, [1, 1, 1]):
            with split(Dimension.Z, [1, 1, 1]):
                fill("minecraft:iron_bars[south=true,east=true]")
                fill("minecraft:iron_bars[north=true,south=true]")
                fill("minecraft:iron_bars[north=true,east=true]")
            with split(Dimension.Z, [1, 1, 1]):
                fill("minecraft:iron_bars[east=true,west=true]")
                _hearth_tank()
                fill("minecraft:iron_bars[east=true,west=true]")
            with split(Dimension.Z, [1, 1, 1]):
                fill("minecraft:iron_bars[south=true,west=true]")
                fill("minecraft:iron_bars[north=true,south=true]")
                fill("minecraft:iron_bars[north=true,west=true]")
        void()


@rule
def _hearth_tank():
    with split(Dimension.Y, [1, 2]):
        fill(LAVA_MATERIAL)
        fill(AIR_MATERIAL)


@rule
def _workstation_anvil():
    with split(Dimension.Z, [1, 4, 1, 1]):
        fill(LOG_Y_MATERIAL)
        void()
        fill(ANVIL_MATERIAL)
        fill(FURNACE_MATERIAL)


@rule
def _workstation_counter():
    with split(Dimension.Z, [1, 4, 1, 1]):
        fill(LOG_Y_MATERIAL)
        void()
        fill(STONE_MATERIAL)
        fill(FURNACE_MATERIAL)


@rule
def _chimney_roof():
    with split(Dimension.Y, [1, 1]):
        _roof_ring()
        _roof_cap()


@rule
def _roof_ring():
    with split(Dimension.X, [1, 5, 1]):
        fill(COBBLE_MATERIAL)
        with split(Dimension.Z, [1, 5, 1]):
            fill(COBBLE_MATERIAL)
            void()
            fill(COBBLE_MATERIAL)
        fill(COBBLE_MATERIAL)


@rule
def _roof_cap():
    with split(Dimension.X, [2, 3, 2]):
        void()
        with split(Dimension.Z, [2, 3, 2]):
            void()
            fill(SLAB_MATERIAL)
            void()
        void()


def build_smeltery(world, dimension, bounding_box: BoundingBox, options: dict):
    sc = start_symbol(bounding_box, world, dimension)
    if sc is not None:
        smeltery_start()


def performOperation(world, dimension, selection_group: SelectionGroup, options: dict):
    if len(selection_group.selection_boxes) != 1:
        print("Please select exactly one box.")
        return
    sel = selection_group.selection_boxes[0]
    box = BoundingBox(sel.min, sel.shape)
    build_smeltery(world, dimension, box, options)


export = {
    "name": "Gen: Smeltery (7x6x7)",
    "operation": performOperation,
}