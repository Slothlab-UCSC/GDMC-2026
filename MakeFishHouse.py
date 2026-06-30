import time # for timing
from math import sqrt, tan, sin, cos, pi, ceil, floor, acos, atan, asin, degrees, radians, log, atan2, acos, asin
from random import *
from numpy import *
import json
import random

import MakeHouseInterior

from amulet.api.selection import SelectionGroup, SelectionBox
from amulet.api.block import Block

from GrammarBox import BoundingBox  

from MCSplitGrammar import rule, split, reorient, void, fill, start_symbol, Dimension, Direction, Constraint, clearrules, orientation

clearrules(__file__)

# parts taken from the MakeHouse code

# i plan to add more types of roofs in the future 
@rule
def roof():
    simple_gable_roof()

@rule
def simple_gable_roof():
    with reorient(z=Dimension.LARGEST, y=Dimension.Y):
        with split(Dimension.Z, [1, -1, 1]):
            gable_roof_end()
            gable_roof_middle()
            gable_roof_end()

@rule(constraint=Constraint.ALL(Dimension.X > 1,Dimension.Y > 1))
def gable_roof_middle():
    with split(Dimension.Y, [1,-1]):
        gable_roof_middle_ylayer()
        gable_roof_middle_smaller()

# if the "smaller" roof is too small, use slabs instead
@rule(constraint=Constraint.ANY(Dimension.X == 1,Dimension.Y == 1))
def gable_roof_middle():
    fill("minecraft:spruce_slab[type=bottom]")

@rule
def gable_roof_middle_ylayer():
    reoriented = orientation() != (0, 1, 2)
    with split(Dimension.X, [1,-1,1]):
        fill("minecraft:bamboo_stairs[facing=east]" if not reoriented else "minecraft:bamboo_stairs[facing=south]") 
        fill("minecraft:mud_bricks")
        fill("minecraft:bamboo_stairs[facing=west]" if not reoriented else "minecraft:bamboo_stairs[facing=north]")

@rule(constraint=Dimension.X > 2)
def gable_roof_middle_smaller():
    with split(Dimension.X, [1,-1,1]):
        void()
        gable_roof_middle()
        void()

@rule (constraint=Constraint.ALL(Dimension.X > 1,Dimension.Y > 1))
def gable_roof_end():
    with split(Dimension.Y, [1,-1]):
        gable_roof_end_ylayer()
        gable_roof_end_smaller()

@rule(constraint=Constraint.ANY(Dimension.X == 1,Dimension.Y == 1))
def gable_roof_end():
    fill("minecraft:spruce_slab[type=bottom]")

@rule(constraint=Constraint.ELSE)
def gable_roof_end_ylayer():
    reoriented = orientation() != (0, 1, 2)
    with split(Dimension.X, [1,1,-1,1,1]):
        fill("minecraft:spruce_stairs[facing=east]" if not reoriented else "minecraft:spruce_stairs[facing=south]")
        fill("minecraft:spruce_stairs[facing=west,half=top]" if not reoriented else "minecraft:spruce_stairs[facing=north,half=top]")
        void()
        fill("minecraft:spruce_stairs[facing=east,half=top]" if not reoriented else "minecraft:spruce_stairs[facing=south,half=top]")
        fill("minecraft:spruce_stairs[facing=west]" if not reoriented else "minecraft:spruce_stairs[facing=north]")

@rule(constraint=Dimension.X == 3)
def gable_roof_end_ylayer():
    reoriented = orientation() != (0, 1, 2)
    with split(Dimension.X,[1,1,1]):
        fill("minecraft:spruce_stairs[facing=east]" if not reoriented else "minecraft:spruce_stairs[facing=south]")
        fill("minecraft:spruce_planks")
        fill("minecraft:spruce_stairs[facing=west]" if not reoriented else "minecraft:spruce_stairs[facing=north]")

@rule(constraint=Dimension.X == 2)
def gable_roof_end_ylayer():
    reoriented = orientation() != (0, 1, 2)
    with split(Dimension.X,[1,1]):
        fill("minecraft:spruce_stairs[facing=east]" if not reoriented else "minecraft:spruce_stairs[facing=south]")
        fill("minecraft:spruce_stairs[facing=west]" if not reoriented else "minecraft:spruce_stairs[facing=north]")

@rule
def gable_roof_end_smaller():
    with split(Dimension.X, [1,-1,1]):
        void()
        gable_roof_end()
        void()

# creates and shrinks the bottom half of the house so the roof can hang over it
@rule
def house_structure():
    with split(Dimension.Z,[1,-1,1]):
        void()
        with split(Dimension.X,[1,-1,1]):
            void()
            walls()
            void()
        void()

@rule
def walls():
    with split(Dimension.Z,[1,-1,1]):
        wall_front()
        wall_sides()
        wall_back()

#defines the walls
@rule
def wall_front():
    windowed_wall(True)

@rule
def wall_back():
    windowed_wall(True)

# single door, center
@rule
def door_with_wall(cornered:bool = False):
    with reorient(z=Dimension.LARGEST,y=Dimension.Y):
        if cornered:
            with split(Dimension.Z,[1,-1,3,-1,1]):
                fill("minecraft:oak_log[axis=y]")
                fill("minecraft:mud_bricks")
                door_segment()
                fill("minecraft:mud_bricks")
                fill("minecraft:oak_log[axis=y]")
        else:
            with split(Dimension.Z,[1,3,-1]):
                fill("minecraft:mud_bricks")
                door_segment()
                fill("minecraft:mud_bricks")

# full wall
@rule
def full_wall(cornered:bool = False):
    with reorient(z=Dimension.LARGEST,y=Dimension.Y):
        if cornered:
            with split(Dimension.Z,[1,-1,1]):
                fill("minecraft:oak_log[axis=y]")
                fill("minecraft:mud_bricks")
                fill("minecraft:oak_log[axis=y]")
        else:
            fill("minecraft:mud_bricks")

@rule
def door_segment():
    with split(Dimension.Z,[1,-1,1]):
        fill("minecraft:mud_bricks")
        with split(Dimension.Y,[1,1,1,-1]):
            fill("minecraft:waxed_oxidized_copper_door[half=lower,facing=east,hinge=left]")
            fill("minecraft:waxed_oxidized_copper_door[half=upper,facing=east,hinge=left]")
            fill("minecraft:jungle_stairs[half=top,facing=west]")
            fill("minecraft:mud_bricks")
        fill("minecraft:mud_bricks")

@rule
def windowed_wall(cornered:bool=False):
    with reorient(z=Dimension.LARGEST,y=Dimension.Y):
        # cornered option adds (currently: oak logs) to the corners; use for front and back walls
        if cornered:
            with split(Dimension.Z,[1,1,-1,1,1]):
                fill("minecraft:oak_log[axis=y]")
                fill("minecraft:mud_bricks")
                window_segment()
                fill("minecraft:mud_bricks")
                fill("minecraft:oak_log[axis=y]")
        else:
            with split(Dimension.Z,[1,-1,1]):
                fill("minecraft:mud_bricks")
                window_segment()
                fill("minecraft:mud_bricks")


@rule
def wall_sides():
    with split(Dimension.X,[1,-1,1]):
        full_wall()
        with reorient(x=Dimension.Z):
            MakeHouseInterior.room()
        door_with_wall()

@rule(constraint=Constraint.ELSE)
def window_segment():
    window_filler()

@rule(constraint=Constraint.ALL(Dimension.Z > 1, Dimension.Z <= 2 * 1 + 1, Dimension.Z % 2 == 1))
def window_segment():
    with reorient(z=Dimension.LARGEST,y=Dimension.Y):
        with split(Dimension.Z,[-1,1,-1]):
            window_segment()
            fill("minecraft:mud_bricks")
            window_segment()

@rule(constraint=Constraint.ANY(Dimension.Z > 2 * 1 + 1))
def window_segment():
    with reorient(z=Dimension.LARGEST,y=Dimension.Y):
        with split(Dimension.Z,[1,1,-1,1,1]):
            window_filler()
            fill("minecraft:mud_bricks")
            window_segment()
            fill("minecraft:mud_bricks")
            window_filler()

@rule
def window_filler():
    with split(Dimension.Y,[1,-1,1]):
        fill("minecraft:mud_bricks")
        fill("minecraft:glass_pane[east=true,west=true]")
        fill("minecraft:mud_bricks")
        
@rule
def stakes():
    stakes_random = random.random()

    if stakes_random < 0.33:
        stakes_strong()
    elif stakes_random < 0.66:
        stakes_medium()
    else:
        stakes_weak()

@rule
def stakes_strong():
    with split(Dimension.Y,[-1,1]):
        with split(Dimension.Z,[1,-1,1]):
            with split(Dimension.X,[1,-1,1]):
                fill("minecraft:oak_log")
                pieces = split(Dimension.X, [1, 1], repeat=True)
                while pieces:
                    void()
                    fill("minecraft:spruce_fence")
                fill("minecraft:oak_log")
            with split(Dimension.X,[1,-1,1]):
                pieces = split(Dimension.Z, [1, 1], repeat=True)
                while pieces:
                    void()
                    fill("minecraft:spruce_fence")
                void()
                pieces = split(Dimension.Z, [1, 1], repeat=True)
                while pieces:
                    void()
                    fill("minecraft:spruce_fence")
            with split(Dimension.X,[1,-1,1]):
                fill("minecraft:oak_log")
                pieces = split(Dimension.X, [1, 1], repeat=True)
                while pieces:
                    void()
                    fill("minecraft:spruce_fence")
                fill("minecraft:oak_log")

        fill("minecraft:spruce_planks")

@rule
def stakes_medium():
    with split(Dimension.Y,[-1,1,1]):
        with split(Dimension.Z,[1,-1,1]):
            with split(Dimension.X,[1,-1,1]):
                fill("minecraft:oak_log")
                void()
                fill("minecraft:oak_log")
            with split(Dimension.X,[1,-1,1]):
                void()
                void()
                void()
            with split(Dimension.X,[1,-1,1]):
                fill("minecraft:oak_log")
                void()
                fill("minecraft:oak_log")

        with split(Dimension.Z,[1,-1,1]):
            with split(Dimension.X,[1,-1,1]):
                fill("minecraft:oak_log")
                fill("minecraft:spruce_fence[west=true,east=true]")
                fill("minecraft:oak_log")
            with split(Dimension.X,[1,-1,1]):
                fill("minecraft:spruce_fence[north=true,south=true]")
                void()
                fill("minecraft:spruce_fence[north=true,south=true]")
            with split(Dimension.X,[1,-1,1]):
                fill("minecraft:oak_log")
                fill("minecraft:spruce_fence[west=true,east=true]")
                fill("minecraft:oak_log")

        fill("minecraft:spruce_planks")

@rule
def stakes_weak():
    with split(Dimension.Y,[-1,1]):
        with split(Dimension.Z,[1,-1,1]):
            pieces = split(Dimension.X, [1, 1], repeat=True)
            while pieces:
                fill("minecraft:spruce_fence")
                void()
            with split(Dimension.X,[1,-1,1]):
                pieces = split(Dimension.Z, [1, 1], repeat=True)
                while pieces:
                    void()
                    fill("minecraft:spruce_fence")
                void()
                pieces = split(Dimension.Z, [1, 1], repeat=True)
                while pieces:
                    void()
                    fill("minecraft:spruce_fence")
            pieces = split(Dimension.X, [1, 1], repeat=True)
            while pieces:
                fill("minecraft:spruce_fence")
                void()

        with split(Dimension.Z,[1,-1,1]):
            pieces = split(Dimension.X, [1, 1], repeat=True)
            while pieces:
                fill("minecraft:spruce_planks")
                fill("minecraft:spruce_slab[type=top]")
            with split(Dimension.X,[1,-1,1]):
                pieces = split(Dimension.Z, [1, 1], repeat=True)
                while pieces:
                    fill("minecraft:spruce_slab[type=top]")
                    fill("minecraft:spruce_planks")
                fill("minecraft:spruce_slab[type=top]")
                pieces = split(Dimension.Z, [1, 1], repeat=True)
                while pieces:
                    fill("minecraft:spruce_slab[type=top]")
                    fill("minecraft:spruce_planks")
            pieces = split(Dimension.X, [1, 1], repeat=True)
            while pieces:
                fill("minecraft:spruce_planks")
                fill("minecraft:spruce_slab[type=top]")

@rule
def trophy():
    blue_fish() if random.random() < .5 else red_fish()

@rule
def blue_fish():
    with reorient(z=Dimension.LARGEST, y=Dimension.Y):

        reoriented = orientation() != (0, 1, 2)

        with split(Dimension.Y, [1, 1, 1]):
            with split(Dimension.X, [-1, 1, -1]):
                void()
                with split(Dimension.Z, [-1, 1, 1, 1, 1, 1, 1, -1]):
                    void()
                    fill("minecraft:warped_stairs[facing=south,half=top]" if not reoriented else "minecraft:warped_stairs[facing=east,half=top]") 
                    fill("minecraft:stripped_warped_hyphae")
                    fill("minecraft:warped_planks")
                    fill("minecraft:stripped_warped_hyphae")
                    fill("minecraft:warped_stairs[facing=north,half=top]" if not reoriented else "minecraft:warped_stairs[facing=west,half=top]") 
                    fill("minecraft:warped_stairs[facing=north,half=bottom]" if not reoriented else "minecraft:warped_stairs[facing=west,half=bottom]") 
                    void()
                void()

            with split(Dimension.X, [-1, 1, -1]):
                void()
                with split(Dimension.Z, [-1, 1, 1, 1, 1, 1, 1, -1]):
                    void()
                    fill("minecraft:warped_stairs[facing=south,half=bottom]" if not reoriented else "minecraft:warped_stairs[facing=east,half=bottom]") 
                    fill("minecraft:stripped_warped_hyphae")
                    fill("minecraft:warped_planks")
                    fill("minecraft:stripped_warped_hyphae")
                    fill("minecraft:warped_stairs[facing=north,half=bottom]" if not reoriented else "minecraft:warped_stairs[facing=west,half=bottom]") 
                    fill("minecraft:warped_stairs[facing=north,half=top]" if not reoriented else "minecraft:warped_stairs[facing=west,half=top]") 
                    void()
                void()

            with split(Dimension.X, [-1, 1, -1]):
                void()
                with split(Dimension.Z, [-1, 1, 1, 1, 1, -1]):
                    void()
                    fill("minecraft:warped_trapdoor[half=bottom]")
                    fill("minecraft:warped_slab")
                    fill("minecraft:warped_trapdoor[half=bottom]")
                    void()
                    void()
                void()

@rule
def red_fish():
    with reorient(z=Dimension.LARGEST, y=Dimension.Y):

        reoriented = orientation() != (0, 1, 2)

        with split(Dimension.Y, [1, 1, 1]):
            with split(Dimension.X, [-1, 1, -1]):
                void()
                with split(Dimension.Z, [-1, 1, 1, 1, 1, 1, 1, -1]):
                    void()
                    fill("minecraft:crimson_stairs[facing=south,half=top]" if not reoriented else "minecraft:crimson_stairs[facing=east,half=top]") 
                    fill("minecraft:stripped_crimson_hyphae")
                    fill("minecraft:crimson_planks")
                    fill("minecraft:stripped_crimson_hyphae")
                    fill("minecraft:crimson_stairs[facing=north,half=top]" if not reoriented else "minecraft:crimson_stairs[facing=west,half=top]") 
                    fill("minecraft:crimson_stairs[facing=north,half=bottom]" if not reoriented else "minecraft:crimson_stairs[facing=west,half=bottom]") 
                    void()
                void()

            with split(Dimension.X, [-1, 1, -1]):
                void()
                with split(Dimension.Z, [-1, 1, 1, 1, 1, 1, 1, -1]):
                    void()
                    fill("minecraft:crimson_stairs[facing=south,half=bottom]" if not reoriented else "minecraft:crimson_stairs[facing=east,half=bottom]") 
                    fill("minecraft:stripped_crimson_hyphae")
                    fill("minecraft:crimson_planks")
                    fill("minecraft:stripped_crimson_hyphae")
                    fill("minecraft:crimson_stairs[facing=north,half=bottom]" if not reoriented else "minecraft:crimson_stairs[facing=west,half=bottom]") 
                    fill("minecraft:crimson_stairs[facing=north,half=top]" if not reoriented else "minecraft:crimson_stairs[facing=west,half=top]") 
                    void()
                void()

            with split(Dimension.X, [-1, 1, -1]):
                void()
                with split(Dimension.Z, [-1, 1, 1, 1, 1, -1]):
                    void()
                    fill("minecraft:crimson_trapdoor[half=bottom]")
                    fill("minecraft:crimson_slab")
                    fill("minecraft:crimson_trapdoor[half=bottom]")
                    void()
                    void()
                void()

@rule
def house_start():
    with split(Dimension.Y,[-1, -1, -1, 3]):
        stakes()
        house_structure()
        roof()
        trophy()

def performOperation(
    world: "BaseLevel",
    dimension,
    selection_group: SelectionGroup,
    options: dict
):
    # Only operate on one selection box at a time. If there are multiple selection boxes in the selection group don't do anything
    if len(selection_group.selection_boxes) == 1:
        selection_box: SelectionBox = selection_group.selection_boxes[0]
        bounding_box: BoundingBox = BoundingBox(selection_box.min, selection_box.shape) # Convert amulet Selection box into GrammarBox BoundingBox
        sc = start_symbol(bounding_box, world, dimension)
        
        if sc is not None:
            house_start()

export = {
    "name": "Make Fish House",  # the name of the plugin
    "operation": performOperation,  # the actual function to call when running the plugin
}