from amulet.api.selection import SelectionGroup
from GrammarBox           import BoundingBox
from MCSplitGrammar       import (
    rule, split, void, fill,
    start_symbol, Dimension, clearrules,
)

clearrules(__file__)

COBBLE_MATERIAL   = "minecraft:cobblestone"
GRAVEL_MATERIAL   = "minecraft:gravel"
STONE_MATERIAL    = "minecraft:stone"
ANDESITE_MATERIAL = "minecraft:andesite"

MIN_X, MIN_Y, MIN_Z = 3, 3, 3


@rule
def pile_start():
    if Dimension.X < MIN_X or Dimension.Y < MIN_Y or Dimension.Z < MIN_Z:
        void()
        return
    with split(Dimension.X, [MIN_X, -1]):
        with split(Dimension.Y, [MIN_Y, -1]):
            with split(Dimension.Z, [MIN_Z, -1]):
                _pile_layout()
                void()
            void()
        void()


@rule
def _pile_layout():
    with split(Dimension.Y, [1, 1, 1]):
        _pile_base()
        _pile_mid()
        _pile_top()


@rule
def _pile_base():
    with split(Dimension.X, [1, 1, 1]):
        with split(Dimension.Z, [1, 1, 1]):
            fill(COBBLE_MATERIAL)
            fill(GRAVEL_MATERIAL)
            fill(COBBLE_MATERIAL)
        with split(Dimension.Z, [1, 1, 1]):
            fill(GRAVEL_MATERIAL)
            fill(STONE_MATERIAL)
            fill(GRAVEL_MATERIAL)
        with split(Dimension.Z, [1, 1, 1]):
            fill(COBBLE_MATERIAL)
            fill(GRAVEL_MATERIAL)
            fill(COBBLE_MATERIAL)


@rule
def _pile_mid():
    with split(Dimension.X, [1, 1, 1]):
        with split(Dimension.Z, [1, 1, 1]):
            void()
            fill(GRAVEL_MATERIAL)
            void()
        with split(Dimension.Z, [1, 1, 1]):
            fill(COBBLE_MATERIAL)
            fill(ANDESITE_MATERIAL)
            fill(COBBLE_MATERIAL)
        with split(Dimension.Z, [1, 1, 1]):
            void()
            fill(GRAVEL_MATERIAL)
            void()


@rule
def _pile_top():
    with split(Dimension.X, [1, 1, 1]):
        with split(Dimension.Z, [1, 1, 1]):
            void()
            void()
            void()
        with split(Dimension.Z, [1, 1, 1]):
            void()
            fill(COBBLE_MATERIAL)
            void()
        with split(Dimension.Z, [1, 1, 1]):
            void()
            void()
            void()


def build_pile(world, dimension, bounding_box: BoundingBox, options: dict):
    sc = start_symbol(bounding_box, world, dimension)
    if sc is not None:
        pile_start()


def performOperation(world, dimension, selection_group: SelectionGroup, options: dict):
    if len(selection_group.selection_boxes) != 1:
        return
    sel = selection_group.selection_boxes[0]
    box = BoundingBox(sel.min, sel.shape)
    build_pile(world, dimension, box, options)


export = {
    "name": "Gen: Stone Pile (3x3x3)",
    "operation": performOperation,
}