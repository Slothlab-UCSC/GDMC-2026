from MCSplitGrammar import rule, split, fill, clearrules, start_symbol, Dimension, reorient
from amulet.api.selection import SelectionGroup, SelectionBox
from amulet.api.block import Block
from GrammarBox import BoundingBox
import random

clearrules(__file__)

AIR = 0
GRASS = Block.from_string_blockstate("minecraft:grass_block")
PATH = Block.from_string_blockstate("minecraft:sandstone")
FOUNTAIN =  Block.from_string_blockstate("minecraft:quartz_block")
FLOWER = Block.from_string_blockstate("minecraft:poppy")
FLOWER_WHITE = Block.from_string_blockstate("minecraft:white_tulip")
WATER = Block.from_string_blockstate("minecraft:water")
OAK_FENCE = Block.from_string_blockstate("minecraft:oak_fence")
HOPPER = Block.from_string_blockstate("minecraft:hopper")
TRAP_DOOR = Block.from_string_blockstate("minecraft:dark_oak_trapdoor[type=bottom]")
DARK_OAK_PLANK = Block.from_string_blockstate("minecraft:dark_oak_planks")
DARK_OAK_SLAB = Block.from_string_blockstate("minecraft:dark_oak_slab")
COBBLESTONE = Block.from_string_blockstate("minecraft:stone_bricks")

@rule
def park_quadrant():
    fill(GRASS)

@rule
def park_quadrant_with_flowers():
    with split(Dimension.Z, [1, 1, 1, 1]):
        fill_row_flower_centered()
        fill_row_flower_offset()
        fill_row_flower_centered()
        fill_row_flower_offset()
        
@rule(probability=2)
def fill_row_flower_centered():
    with split(Dimension.X, [2, 1]):
        fill(AIR), fill(FLOWER)

@rule(probability=2)
def fill_row_flower_centered():
    with split(Dimension.X, [2, 1]):
        fill(AIR), fill(FLOWER_WHITE)

@rule
def fill_row_flower_offset():
    with split(Dimension.X, [2, 1]):
        fill(FLOWER), fill(AIR)

@rule
def horizontal_path_row(material):
    with split(Dimension.X, [6, 2, 6]):
        park_quadrant(), fill(material), park_quadrant()

@rule
def row_with_path_only(material):
    with split(Dimension.X, [5, 4, 5]):
        fill(material), fill(material), fill(material)

@rule
def row_with_cover():
    with split(Dimension.X, [4, 6, 4]):
        fill(AIR), cover_layer(), fill(AIR)

@rule
def cover_layer():
    with split(Dimension.Y, [5, 1]):
        with split(Dimension.X, [1, 4, 1]):
            post_row(), fill(AIR), post_row()
        fill(DARK_OAK_SLAB)

@rule 
def post_row():
    with split(Dimension.Z, [1, 4, 1]):
        fill(OAK_FENCE), fill(AIR), fill(OAK_FENCE)
@rule
def row_with_flowers():
    with split(Dimension.X, [5, 4, 5]):
        park_quadrant_with_flowers(), fill(AIR), park_quadrant_with_flowers()

@rule
def row_top():
    with split(Dimension.X, [6, 2, 6]):
        fill(AIR), fill(FOUNTAIN), fill(AIR)

@rule
def row_second():
    with split(Dimension.X, [5, 1, 2, 1, 5]):
        fill(AIR), fill(FOUNTAIN), fill(WATER), fill(FOUNTAIN), fill(AIR)

@rule
def row_middle():
    with split(Dimension.X, [4, 1, 4, 1, 4]):
        fill(AIR), fill(FOUNTAIN), fill(WATER), fill(FOUNTAIN), fill(AIR)
        
@rule
def lamp():
    # This example builds a simple 5x5x5 stone shell with a hollow center
    with split(Dimension.X, [1, 1, 1]):
        with split(Dimension.Y, [6, 1, 1, 1]):
            fill(AIR)
            fill("minecraft:lantern[hanging=true]")
            fill(HOPPER)
            fill(TRAP_DOOR)
       
        with split(Dimension.Y, [1, 6, 1, 1]):
            fill("minecraft:dark_oak_planks")

            fill(OAK_FENCE)

            fill("minecraft:anvil[facing=east]")

            fill(DARK_OAK_SLAB)

        with split(Dimension.Y, [6, 1, 1, 1]):
            fill(AIR)
            fill("minecraft:lantern[hanging=true]")
            fill(HOPPER)
            fill(TRAP_DOOR)

@rule
def floor_light():
    with split(Dimension.Y, [1, 1, 1]):
        fill(DARK_OAK_PLANK)
        fill("minecraft:stone_brick_wall[east=low,west=low,north=low,south=low,up=false]")
        fill("minecraft:lantern")

@rule
def row_with_lamp():
    with split(Dimension.X, [3, 8, 3]):
        lamp(), fill(AIR), lamp()

@rule
def row_with_floor_light():
    with split(Dimension.X, [1, 1, 10, 1, 1]):
        fill(AIR), floor_light(), fill(AIR), floor_light(), fill(AIR)

@rule(probability=2)
def full_park(material):
    with split(Dimension.Y, [1, 1]):
        with split(Dimension.Z, [6, 2, 6]):
            horizontal_path_row(material), row_with_path_only(material), horizontal_path_row(material)
        with split(Dimension.Z, [1, 1, 2, 6, 2, 1, 1]):
            fill(AIR), row_with_lamp(), row_with_flowers(), row_with_cover(), row_with_flowers(), row_with_lamp(), fill(AIR)


@rule(probability=2)
def full_park(material):
    with split(Dimension.Y, [1, 1]):
        with split(Dimension.Z, [6, 2, 6]):
            horizontal_path_row(material), row_with_path_only(material), horizontal_path_row(material)
        with split(Dimension.Z, [1, 1, 2, 6, 2, 1, 1]):
            fill(AIR), row_with_floor_light(), row_with_flowers(), row_with_cover(), row_with_flowers(), row_with_floor_light(), fill(AIR)

@rule(probability=2)
def full_park(material):
    with split(Dimension.Y, [1, 1]):
        with split(Dimension.Z, [6, 2, 6]):
            horizontal_path_row(material), row_with_path_only(material), horizontal_path_row(material)
        with split(Dimension.Z, [1, 1, 2, 1, 1, 2, 1, 1, 2, 1, 1]):
            fill(AIR), row_with_floor_light(), row_with_flowers(), row_top(), row_second(), row_middle(), row_second(), row_top(), row_with_flowers(), row_with_floor_light(), fill(AIR)

@rule(probability=2)
def full_park(material):
    with split(Dimension.Y, [1, 1]):
        with split(Dimension.Z, [6, 2, 6]):
            horizontal_path_row(material), row_with_path_only(material), horizontal_path_row(material)
        with split(Dimension.Z, [1, 1, 2, 1, 1, 2, 1, 1, 2, 1, 1]):
            fill(AIR), row_with_lamp(), row_with_flowers(), row_top(), row_second(), row_middle(), row_second(), row_top(), row_with_flowers(), row_with_lamp(), fill(AIR)


@rule(probability=1)
def full_park(material):
    with split(Dimension.Y, [1, 1]):
        with split(Dimension.Z, [6, 2, 6]):
            horizontal_path_row(material), row_with_path_only(material), horizontal_path_row(material)
        with split(Dimension.Z, [1, 1, 3, 4, 3, 1, 1]):
            fill(AIR), row_with_lamp(), row_with_flowers(), fill(AIR), row_with_flowers(), row_with_lamp(), fill(AIR)

@rule(probability=1)
def full_park(material):
    with split(Dimension.Y, [1, 1]):
        with split(Dimension.Z, [6, 2, 6]):
            horizontal_path_row(material), row_with_path_only(material), horizontal_path_row(material)
        with split(Dimension.Z, [1, 1, 3, 4, 3, 1, 1]):
            fill(AIR), row_with_floor_light(), row_with_flowers(), fill(AIR), row_with_flowers(), row_with_floor_light(), fill(AIR)


def performOperation(
    world: "BaseLevel",
    dimension,
    selection_group: SelectionGroup,
    options: dict
):
    path_decide = random.randint(1, 2)

    if path_decide == 1:
        path_mat = PATH
    else:
        path_mat = COBBLESTONE

    if len(selection_group.selection_boxes) == 1:
        selection_box: SelectionBox = selection_group.selection_boxes[0]
        bounding_box: BoundingBox = BoundingBox(selection_box.min, selection_box.shape)
        sc = start_symbol(bounding_box, world, dimension)
        full_park(path_mat)

export = {
    "name": "Make Park",
    "operation": performOperation,
}