from MCSplitGrammar import rule, split, reorient, void, fill, start_symbol, Dimension, Direction, Constraint, clearrules, orientation
from amulet.api.selection import SelectionGroup, SelectionBox
from amulet.api.block import Block
from GrammarBox import BoundingBox
import random

clearrules(__file__)

AIR = 0
GRASS = Block.from_string_blockstate("minecraft:grass_block")
PATH = Block.from_string_blockstate("minecraft:sandstone")
FOUNTAIN =  Block.from_string_blockstate("minecraft:quartz_block")
BRICK = Block.from_string_blockstate("minecraft:bricks")
BRICK_SLAB = Block.from_string_blockstate("minecraft:brick_slab[type=top]")
BRICK_SLAB2 = Block.from_string_blockstate("minecraft:brick_slab[type=bottom]")
SMOOTH_STONE = Block.from_string_blockstate("minecraft:smooth_stone")
GLASS_PANE = Block.from_string_blockstate("minecraft:glass")
COBBLESTONE = Block.from_string_blockstate("minecraft:cobblestone")
MOSSY_COBBLESTONE = Block.from_string_blockstate("minecraft:mossy_cobblestone")
BRICK_STAIRS_WEST = Block.from_string_blockstate("minecraft:brick_stairs[facing=west]")
BRICK_STAIRS_EAST = Block.from_string_blockstate("miecraft:brick_stairs[facing=east]")

WALL_BLOCKS = [COBBLESTONE, MOSSY_COBBLESTONE, SMOOTH_STONE]
weights = [1, 1, 3]

def weighted_choice(weights):
    total = sum(weights)
    i = 0 
    r = random.random()*total 
    current = weights[0]
    while current < r:
        i += 1
        current += weights[i]
    return i

# Taken from MakeTower code
@rule
def random_stones():
    cols_x = split(Dimension.X, [1], repeat=True)
    while cols_x:
        cols_z = split(Dimension.Z, [1], repeat=True)
        while cols_z:
            rows_y = split(Dimension.Y, [1], repeat=True)
            while rows_y:
                fill(WALL_BLOCKS[weighted_choice(weights)])

@rule(constraint=(Dimension.Z % 2 == 0))
def air_wall():
        with split(Dimension.Z, [1, -1, 1]):
            fill(AIR)
            piece = split(Dimension.Z, [1, 1, 1, 1], repeat=True)
            while piece:
                random_stones(), fill(GLASS_PANE), random_stones(), random_stones()
            fill(AIR)

@rule(constraint=Constraint.ELSE)
def air_wall():
        with split(Dimension.Z, [1, -1, 1]):
            fill(AIR)
            piece = split(Dimension.Z, [1, 1], repeat=True)
            while piece:
                random_stones(), fill(GLASS_PANE)
            fill(AIR)

@rule
def window_wall():
    with split(Dimension.Y, [1, 2, -1]):
        with split(Dimension.Z, [1, -1 , 1]):
            fill(AIR)
            random_stones()
            fill(AIR)  
        air_wall()
        with split(Dimension.Z, [1, -1 , 1]):
            fill(AIR)
            random_stones()
            fill(AIR)

def outside_decor():
        with split(Dimension.Y, [-1, 1]):
            fill(AIR)
            pieces = split(Dimension.Z, [1, 1], repeat=True)
            while pieces:
                fill(BRICK_SLAB), fill(AIR)

@rule
def door_window_row():
    with split(Dimension.X, [-1, 3, 1, 1, 1, 3, -1]):
        random_stones()                 
        fill(GLASS_PANE)
        random_stones()
        fill("minecraft:oak_door[half=upper,facing=south]")
        random_stones()
        fill(GLASS_PANE)
        random_stones()

@rule 
def door_bottom_row():
    with split(Dimension.X, [-1, 1, -1]):
        random_stones()
        fill("minecraft:oak_door[half=lower,facing=south]")
        random_stones()

@rule
def door_bottom_row2():
    with split(Dimension.X, [-1, 2, -1]):
        random_stones()
        fill("minecraft:oak_door[half=lower,facing=south]")
        random_stones()

@rule
def door_window_row2():
    with split(Dimension.X, [-1, 4, 1, 2, 1, 4, -1]):
        random_stones()
        fill(GLASS_PANE)
        random_stones()
        fill("minecraft:oak_door[half=upper,facing=south]")
        random_stones()
        fill(GLASS_PANE)
        random_stones()

@rule
def door_window_row_smaller():
    with split(Dimension.X, [-1, 1, -1]):
        random_stones()
        fill("minecraft:oak_door[half=upper,facing=south]")
        random_stones()

@rule
def door_window_row_smaller2():
    with split(Dimension.X, [-1, 2, -1]):
        random_stones()
        fill("minecraft:oak_door[half=upper,facing=south]")
        random_stones()

@rule
def window_row():
    with split(Dimension.X, [-1, 3, 1, 1, 1, 3, -1]):
        random_stones()
        fill(GLASS_PANE)
        random_stones()
        fill(BRICK)
        random_stones()
        fill(GLASS_PANE)
        random_stones()

@rule
def window_row_smaller():
    with split(Dimension.X, [-1, 2, 1, 1, 1, 2, -1]):
        random_stones()
        fill("minecraft:iron_bars")
        random_stones()
        fill(BRICK)
        random_stones()
        fill("minecraft:iron_bars")
        random_stones

@rule
def window_row2():
    with split(Dimension.X, [-1, 4, 1, 2, 1, 4, -1]):
        random_stones()
        fill(GLASS_PANE)
        random_stones()
        fill(BRICK)
        random_stones()
        fill(GLASS_PANE)
        random_stones()

@rule
def window_row_smaller():
    with split(Dimension.X, [-1, 1, -1]):
        random_stones()
        fill(BRICK)
        random_stones()

@rule
def window_row_smaller2():
    with split(Dimension.X, [-1, 2, -1]):
        random_stones()
        fill(BRICK)
        random_stones()


# add constraint handling; x dimension needs to be at least 13 including the roof extension

@rule(constraint=(Dimension.X % 2 == 1))
def front_wall():
    with split(Dimension.Y, [1, 1, 1, -1]):
        door_bottom_row()
        door_window_row()
        window_row()
        random_stones()

@rule(constraint=Constraint.ELSE)
def front_wall():
    with split(Dimension.Y, [1, 1, 1, -1]):
        door_bottom_row2()
        door_window_row2()
        window_row2()
        random_stones()

@rule(constraint=(Dimension.X % 2 == 1))
def front_wall_smaller():
    with split(Dimension.Y, [1, 1, 1, -1]):
        door_bottom_row()
        door_window_row_smaller()
        window_row_smaller()
        random_stones()

@rule(constraint=Constraint.ELSE)
def front_wall_smaller():
    with split(Dimension.Y, [1, 1, 1, -1]):
        door_bottom_row2()
        door_window_row_smaller2()
        window_row_smaller2()
        random_stones()

@rule
def back_wall():
    random_stones()

#roof code taken from MakeHouse file with minor adjustments
@rule
def slabs_pyramid_hip_roof_ylayer():
    with split(Dimension.X,[1,-1,1]):
        fill(BRICK_SLAB2)
        with split(Dimension.Z,[1,-1,1]):
            fill(BRICK_SLAB2)
            fill(BRICK)
            fill(BRICK_SLAB2)
        fill(BRICK_SLAB2)

@rule
def slabs_pyramid_hip_roof_smaller():
    with split(Dimension.X,[2,-1,2]):
        fill(AIR)
        with split(Dimension.Z,[2,-1,2]):
            fill(AIR)
            roof()
            fill(AIR)
        fill(AIR)

@rule(constraint=Dimension.Y > 1)
def roof():
    with split(Dimension.Y, [1,-1]):
        slabs_pyramid_hip_roof_ylayer()
        slabs_pyramid_hip_roof_smaller()

@rule(constraint=Constraint.ELSE)
def roof():
    fill(BRICK)

# height needs to be at least 4
# for houses that are greater than 13 in the x direction and odd
@rule(constraint=Constraint.ALL(Dimension.X % 2 == 1, Dimension.X >= 13))
def make_house():
    with split(Dimension.Y, [1, -1, -1]): # Split vertically (bottom, middle, top)
        fill(FOUNTAIN)   # Fill the bottom layer

        # In the middle layer, we build the walls
        with split(Dimension.X, [1, 1, -1, 1, 1]):
            outside_decor()
            window_wall()   # Left wall
            with split(Dimension.Z, [1, 1, -1, 1, 1]):
                fill(AIR)
                front_wall()   # Front wall
                fill(AIR)                           # Hollow interior
                back_wall()   # Back wall
                fill(AIR)
            window_wall()   # Right wall
            outside_decor()

        roof()

# for houses that are greater than 13 in the x direction and even
@rule(constraint=Constraint.ALL(Dimension.X % 2 == 0, Dimension.X >= 13))
def make_house():
    with split(Dimension.Y, [1, -1, -1]): # Split vertically (bottom, middle, top)
        fill(FOUNTAIN)   # Fill the bottom layer

        # In the middle layer, we build the walls
        with split(Dimension.X, [1, 1, -1, 1, 1]):
            outside_decor()
            window_wall()   # Left wall
            with split(Dimension.Z, [1, 1, -1, 1, 1]):
                fill(AIR)
                front_wall()   # Front wall
                fill(AIR)                           # Hollow interior
                back_wall()   # Back wall
                fill(AIR)
            window_wall()   # Right wall
            outside_decor()
        roof()

# covers all other odd house sizes
@rule(constraint=Constraint.ALL(Dimension.X % 2 == 1, Dimension.X < 13))
def make_house():
    with split(Dimension.Y, [1, -1, -1]): # Split vertically (bottom, middle, top)
        fill(FOUNTAIN)   # Fill the bottom layer

        # In the middle layer, we build the walls
        with split(Dimension.X, [1, 1, -1, 1, 1]):
            outside_decor()
            window_wall()   # Left wall
            with split(Dimension.Z, [1, 1, -1, 1, 1]):
                fill(AIR)
                front_wall_smaller()   # Front wall
                fill(AIR)                           # Hollow interior
                back_wall()   # Back wall
                fill(AIR)
            window_wall()   # Right wall
            outside_decor()
        roof()

# covers all other even house sizes
@rule(constraint=Constraint.ELSE)
def make_house():
    with split(Dimension.Y, [1, -1, -1]): # Split vertically (bottom, middle, top)
        fill(FOUNTAIN)   # Fill the bottom layer

        # In the middle layer, we build the walls
        with split(Dimension.X, [1, 1, -1, 1, 1]):
            outside_decor()
            window_wall()   # Left wall
            with split(Dimension.Z, [1, 1, -1, 1, 1]):
                fill(AIR)
                front_wall_smaller()   # Front wall
                fill(AIR)                           # Hollow interior
                back_wall()   # Back wall
                fill(AIR)
            window_wall()   # Right wall
            outside_decor()
        roof()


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
        make_house()

export = {
    "name": "Make Ocean House",
    "operation": performOperation,
}