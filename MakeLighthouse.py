from MCSplitGrammar import rule, split, fill, clearrules, start_symbol, Dimension, reorient
from amulet.api.selection import SelectionGroup, SelectionBox
from amulet.api.block import Block
from GrammarBox import BoundingBox
import random

clearrules(__file__)

# Lighthouse is currently placed on a grass platform
# Size is fixed

weight = 1

AIR = 0
GRASS = Block.from_string_blockstate("minecraft:grass_block")
FOUNTAIN =  Block.from_string_blockstate("minecraft:quartz_block")
COBBLESTONE = Block.from_string_blockstate("minecraft:stone_bricks")
RED_CONCRETE = Block.from_string_blockstate("minecraft:red_concrete")
GLASS = Block.from_string_blockstate("minecraft:glass")
GLOWSTONE = Block.from_string_blockstate("minecraft:glowstone")
BARS = Block.from_string_blockstate("minecraft:iron_bars")
DOOR_LOWER = Block.from_string_blockstate("minecraft:oak_door[half=lower,facing=south]")
DOOR_UPPER = Block.from_string_blockstate("minecraft:oak_door[half=upper,facing=south]")
BAR_NE = Block.from_string_blockstate("minecraft:iron_bars[north=true,east=true]")
BAR_WE = Block.from_string_blockstate("minecraft:iron_bars[west=true,east=true]")
BAR_NW = Block.from_string_blockstate("minecraft:iron_bars[west=true,north=true]")
BAR_SW = Block.from_string_blockstate("minecraft:iron_bars[south=true,west=true]")
BAR_SE = Block.from_string_blockstate("minecraft:iron_bars[south=true,east=true]")
BAR_NS = Block.from_string_blockstate("minecraft:iron_bars[south=true,north=true]")

@rule
def row_top(material, measurement):
    with split(Dimension.X, [3, measurement, 3]):
        fill(AIR), fill(material), fill(AIR)

@rule
def row_top_door(material, measurement):
    with split(Dimension.X, [3, measurement - 3, 1, measurement - 3, 3]):
        fill(AIR), fill(material), fill(DOOR_LOWER), fill(material), fill(AIR)

@rule
def row_top_door_space(material, measurement):
    with split(Dimension.X, [3, measurement - 3, 1, measurement - 3, 3]):
        fill(AIR), fill(material), fill(DOOR_UPPER), fill(material), fill(AIR)

@rule
def row_second(material, measurement):
    with split(Dimension.X, [2, 1, measurement, 1, 2]):
        fill(AIR), fill(material), fill(AIR), fill(material), fill(AIR)

@rule
def row_middle(material, measurement):
    with split(Dimension.X, [1, 1, measurement, 1, 1]):
        fill(AIR), fill(material), fill(AIR), fill(material), fill(AIR)

@rule
def row_top_outer(material, measurement):
    with split(Dimension.X, [3, measurement, 3]):
        fill(AIR), fill(material), fill(AIR)

@rule
def row_second_outer(material, measurement):
    with split(Dimension.X, [2, 1, measurement, 1, 2]):
        fill(AIR), fill(material), fill(AIR), fill(material), fill(AIR)

@rule
def row_third_outer(material, measurement):
    with split(Dimension.X, [1, 1, measurement + 2, 1, 1]):
        fill(AIR), fill(material), fill(AIR), fill(material), fill(AIR)

@rule
def row_middle_outer(material, measurement):
    with split(Dimension.X, [1, measurement + 4, 1]):
        fill(material), fill(AIR), fill(material)

@rule
def row_top_roof(material, measurement):
    with split(Dimension.X, [3, measurement, 3]):
        fill(AIR), fill(material), fill(AIR)

@rule
def row_second_roof(material, measurement):
    with split(Dimension.X, [2, measurement + 2, 2]):
        fill(AIR), fill(material), fill(AIR)

@rule
def row_third_roof(material, measurement):
    with split(Dimension.X, [1, measurement + 4, 1]):
        fill(AIR), fill(material), fill(AIR)

@rule
def row_middle_roof(material, measurement):
    with split(Dimension.X, [measurement + 6]):
        fill(material)

@rule
def ring(material, measurement):
    with split(Dimension.Z, [1, 1, 1, measurement, 1, 1, 1]):
        fill(AIR), row_top(material, measurement), row_second(material, measurement), row_middle(material, measurement + 2), row_second(material, measurement), row_top(material, measurement), fill(AIR)

@rule
def ring_with_door(material, measurement):
    with split(Dimension.Z, [1, 1, 1, measurement, 1, 1, 1]):
        fill(AIR), row_top_door(material, measurement), row_second(material, measurement), row_middle(material, measurement + 2), row_second(material, measurement), row_top(material, measurement), fill(AIR)

@rule
def ring_with_door_space(material, measurement):
    with split(Dimension.Z, [1, 1, 1, measurement, 1, 1, 1]):
        fill(AIR), row_top_door_space(material, measurement), row_second(material, measurement), row_middle(material, measurement + 2), row_second(material, measurement), row_top(material, measurement), fill(AIR)

@rule
def ring_outer(material, measurement):
    with split(Dimension.Z, [1, 1, 1, measurement, 1, 1, 1]):
        row_top_outer(material, measurement), 
        row_second_outer(material, measurement), 
        row_third_outer(material, measurement), 
        row_middle_outer(material, measurement), 
        row_third_outer(material, measurement), 
        row_second_outer(material, measurement), 
        row_top_outer(material, measurement)

@rule
def glass_wall_top():
    with split(Dimension.X, [4, 3, 4]):
        fill(AIR)
        fill(GLASS)
        fill(AIR)

@rule
def glass_wall_hollow():
    with split(Dimension.X, [3, 1, 3, 1, 3]):
        fill(AIR)
        fill(GLASS)
        fill(GLOWSTONE)
        fill(GLASS)
        fill(AIR)

@rule
def light_roof_top(measurement):
    with split(Dimension.X, [3, measurement, 3]):
        fill(AIR)
        fill(COBBLESTONE)
        fill(AIR)

@rule
def light_roof_middle(measurement):
    with split(Dimension.X, [2, measurement + 2, 2]):
        fill(AIR)
        fill(COBBLESTONE)
        fill(AIR)

@rule
def light_roof_top2(measurement):
    with split(Dimension.X, [4, measurement, 4]):
        fill(AIR)
        fill(COBBLESTONE)
        fill(AIR)

@rule
def light_roof_middle2(measurement):
    with split(Dimension.X, [3, measurement + 2, 3]):
        fill(AIR)
        fill(COBBLESTONE)
        fill(AIR)

@rule
def light_roof_top3(measurement):
    with split(Dimension.X, [5, 1, 4]):
        fill(AIR)
        fill(COBBLESTONE)
        fill(AIR)

@rule
def light_roof_middle3(measurement):
    with split(Dimension.X, [4, measurement + 2, 3]):
        fill(AIR)
        fill(COBBLESTONE)
        fill(AIR)

@rule
def roof_top():
    with split(Dimension.X, [5, 1, 5]):
        fill(AIR)
        fill(COBBLESTONE)
        fill(AIR)

@rule
def light_roof():
    with split(Dimension.Y, [1, 1, 1, 2]):
        with split(Dimension.Z, [2, 1, 5, 1, 2]):
            fill(AIR)
            light_roof_top(5)
            light_roof_middle(5)
            light_roof_top(5)
            fill(AIR)
        with split(Dimension.Z, [3, 1, 3, 1, 3]):
            fill(AIR)
            light_roof_top2(3)
            light_roof_middle2(3)
            light_roof_top2(3)
            fill(AIR)
        with split(Dimension.Z, [4, 1, 1, 1, 4]):
            fill(AIR)
            light_roof_top3(1)
            light_roof_middle3(1)
            light_roof_top3(1)
            fill(AIR)
        with split(Dimension.Z, [5, 1, 5]):
            fill(AIR)
            roof_top()
            fill(AIR)

@rule
def bar_top_outer():
    with split(Dimension.X, [3, 1, 3, 1, 3]):
        fill(AIR), fill(BAR_SE), fill(BAR_WE), fill(BAR_SW), fill(AIR)

@rule
def bar_second_outer():
    with split(Dimension.X, [2, 1, 1, 3, 1, 1, 2]):
        fill(AIR), fill(BAR_SE), fill(BAR_NW), fill(AIR), fill(BAR_NE), fill(BAR_SW), fill(AIR)

@rule
def bar_third_outer():
    with split(Dimension.X, [1, 1, 1, 5, 1, 1, 1]):
        fill(AIR), fill(BAR_SE), fill(BAR_NW), fill(AIR), fill(BAR_NE), fill(BAR_SW), fill(AIR)

@rule
def bar_fourth_outer():
    with split(Dimension.X, [1, 1, 2, 3, 2, 1, 1,]):
        fill(BAR_SE), fill(BAR_NW), fill(AIR), fill(COBBLESTONE), fill(AIR), fill(BAR_NE), fill(BAR_SW)

@rule
def bar_middle_outer():
    with split(Dimension.X, [1, 2, 5, 2, 1]):
        fill(BAR_NS), fill(AIR), fill(COBBLESTONE), fill(AIR), fill(BAR_NS)

@rule
def bar_bottom_outer():
    with split(Dimension.X, [3, 1, 3, 1, 3]):
        fill(AIR), fill(BAR_NE), fill(BAR_WE), fill(BAR_NW), fill(AIR)

@rule
def bar_bottom_second_outer():
    with split(Dimension.X, [2, 1, 1, 3, 1, 1, 2]):
        fill(AIR), fill(BAR_NE), fill(BAR_SW), fill(AIR), fill(BAR_SE), fill(BAR_NW), fill(AIR)

@rule
def bar_bottom_third_outer():
    with split(Dimension.X, [1, 1, 1, 5, 1, 1, 1]):
        fill(AIR), fill(BAR_NE), fill(BAR_SW), fill(AIR), fill(BAR_SE), fill(BAR_NW), fill(AIR)

@rule
def bar_bottom_fourth_outer():
    with split(Dimension.X, [1, 1, 2, 3, 2, 1, 1,]):
        fill(BAR_NE), fill(BAR_SW), fill(AIR), fill(COBBLESTONE), fill(AIR), fill(BAR_SE), fill(BAR_NW)
        
@rule
def bar_ring():
    with split(Dimension.Z, [1, 1, 1, 1, 3, 1, 1, 1, 1]):
        bar_top_outer()
        bar_second_outer()
        bar_third_outer()
        bar_fourth_outer()
        bar_middle_outer()
        bar_bottom_fourth_outer()
        bar_bottom_third_outer()
        bar_bottom_second_outer()
        bar_bottom_outer()

@rule
def light():
    with split(Dimension.Y, [4, 5]):
        with split(Dimension.Z, [3, 1, 3, 1, 3]):
            fill(AIR)
            glass_wall_top()
            glass_wall_hollow()
            glass_wall_top()
            fill(AIR)   
        light_roof()

@rule
def roof(material, measurement):
    with split(Dimension.Y, [1, 1, 10]):
        with split(Dimension.Z, [1, 1, 1, measurement, 1, 1, 1]):
            row_top_roof(material, measurement)
            row_second_roof(material, measurement)
            row_third_roof(material, measurement)
            row_middle_roof(material, measurement)
            row_third_roof(material, measurement)
            row_second_roof(material, measurement) 
            row_top_roof(material, measurement)
        bar_ring()
        light()
@rule
def make_lighthouse():
    with split(Dimension.Y, [1, 1, 1, 1, 5, 1, 3, 5, 12]):
        # fill(GRASS)
        ring_outer(COBBLESTONE, 5)
        ring_with_door(RED_CONCRETE, 5)
        ring_with_door_space(RED_CONCRETE, 5)
        ring(RED_CONCRETE, 5)
        ring(FOUNTAIN, 5)
        ring_outer(COBBLESTONE, 5)
        ring(RED_CONCRETE, 5)
        ring(FOUNTAIN, 5)
        roof(COBBLESTONE, 5)


def performOperation(
    world: "BaseLevel",
    dimension,
    selection_group: SelectionGroup,
    options: dict
):

    if len(selection_group.selection_boxes) == 1:
        selection_box: SelectionBox = selection_group.selection_boxes[0]
        bounding_box: BoundingBox = BoundingBox(selection_box.min, selection_box.shape)
        sc = start_symbol(bounding_box, world, dimension)
        make_lighthouse()

export = {
    "name": "Make Lighthouse",
    "operation": performOperation,
}