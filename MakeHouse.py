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

# one quick note: while the houses seem to look fine at any size with a big enough Y,
# I find that the best looking houses have one of the XZ dimensions be the same size as the Y dimension
# and the other XZ dimension being longer by a factor of ~1.68 (because of golden ratio things)
# right now the same amount of space is allocated to roofs as to the actual building itself
# and I think y heights between 6 and 10 are the nicest-looking?

# constants for blocks' registry numbers in MCSplitGrammar.py
STONE = -1

COBBLESTONE = 1

GLASS = 12

OAK_STAIRS_E = 8
OAK_STAIRS_W = 9
OAK_STAIRS_N = 10
OAK_STAIRS_S = 11

OAK_STAIRS_TOP_E = 19
OAK_STAIRS_TOP_W = 20
OAK_STAIRS_TOP_N = 21
OAK_STAIRS_TOP_S = 22

OAK_SLAB = 17
OAK_SLAB_TOP = 18

OAK_LOG = 23
OAK_PLANKS = 24

STONE_BRICKS = 25
MOSSY_STONE_BRICKS = 26
CRACKED_STONE_BRICKS = 27

WINDOW_MAX_SIZE = 3

# the following two dicts are instead combining a bunch of ids under one material name
# certain types of structures like the roofs use multiple ids of the same "type" of block
# whether that be stairs and planks or different NSEW alignments of the same block
# while I did not have time to do much besides a little bit of randomization for the roofs,
# I was hoping to maybe create a material selection system that a bunch of these dicts could be fed to
# and one could provide a list of materials that need specific entries and get back a suitable dict
# (like for example, my gable roofs only need stairs and solid blocks,
# but maybe a window material could use either solid blocks or panes
# or one could make some door dicts for a door material)
_OAK_PLANKS = {
    "block":24,
    "stairs_east":8,
    "stairs_west":9,
    "stairs_north":10,
    "stairs_south":11,
    "stairs_top_east":19,
    "stairs_top_west":20,
    "stairs_top_north":21,
    "stairs_top_south":22,
    "slab":17,
    "slab_top":18,
}

_SPRUCE_PLANKS = {
    "block":28,
    "stairs_east":29,
    "stairs_west":30,
    "stairs_north":31,
    "stairs_south":32,
    "stairs_top_east":33,
    "stairs_top_west":34,
    "stairs_top_north":35,
    "stairs_top_south":36,
    "slab":37,
    "slab_top":38,
}

# this global variable is what I use for randomization of the roof material
roof_material = _OAK_PLANKS if random.random() < .5 else _SPRUCE_PLANKS


inputs = (
    ("Random House Generator", "label"),
    ("Creator: M. Valmonte", "label")
    )


clearrules(__file__)

weight = 5

### roofs
@rule
def roof():
    simple_gable_roof()

#@rule
#def roof():
  #  slabs_pyramid_hip_roof()

@rule(constraint=Dimension.Y > 1)
def slabs_pyramid_hip_roof():
    with split(Dimension.Y, [1,-1]):
        slabs_pyramid_hip_roof_ylayer()
        slabs_pyramid_hip_roof_smaller()

@rule(constraint=Constraint.ANY(Dimension.Y==1,Dimension.X < 2, Dimension.Z < 2))
def slabs_pyramid_hip_roof():
    fill(roof_material["slab"])

@rule
def slabs_pyramid_hip_roof_ylayer():
    with split(Dimension.X,[1,-1,1]):
        fill(roof_material["slab"])
        with split(Dimension.Z,[1,-1,1]):
            fill(roof_material["slab"])
            fill(roof_material["block"])
            fill(roof_material["slab"])
        fill(roof_material["slab"])

@rule(constraint=Constraint.ALL(Dimension.X > 4, Dimension.Z > 4))
def slabs_pyramid_hip_roof_smaller():
    with split(Dimension.X,[2,-1,2]):
        void()
        with split(Dimension.Z,[2,-1,2]):
            void()
            slabs_pyramid_hip_roof()
            void()
        void()

@rule(constraint=Constraint.ELSE)
def slabs_pyramid_hip_roof_smaller():
    # once it’s too small to split, just lay slabs
    fill(roof_material["slab"])

@rule(constraint=Constraint.ANY(Dimension.X <= 4, Dimension.Z <= 4))
def slabs_pyramid_hip_roof_smaller():
    fill(roof_material["slab"])  # fallback when it's too small to split


# parts taken from Janista's roof code
# a gable roof could be thought as a bunch of y-layers stacked on top of each other
# with each successive y-layer being smaller by one block on each side in the X-direction
# this is done by making a roof a single one of these y-layers, which is capped by a "smaller" roof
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
    fill(roof_material["slab"])

@rule
def gable_roof_middle_ylayer():
    reoriented = orientation() != (0, 1, 2)
    with split(Dimension.X, [1,-1,1]):
        fill(roof_material["stairs_east"] if not reoriented else roof_material["stairs_south"]) 
        fill()
        fill(roof_material["stairs_west"] if not reoriented else roof_material["stairs_north"])

@rule(constraint=Dimension.X > 2)
def gable_roof_middle_smaller():
    with split(Dimension.X, [1,-1,1]):
        void()
        gable_roof_middle()
        void()

# however I also wanted to add some extra embellishment on the "end-caps" of the roofs, which I do here
@rule (constraint=Constraint.ALL(Dimension.X > 1,Dimension.Y > 1))
def gable_roof_end():
    with split(Dimension.Y, [1,-1]):
        gable_roof_end_ylayer()
        gable_roof_end_smaller()

@rule(constraint=Constraint.ANY(Dimension.X == 1,Dimension.Y == 1))
def gable_roof_end():
    fill(roof_material["slab"])

@rule(constraint=Constraint.ELSE)
def gable_roof_end_ylayer():
    reoriented = orientation() != (0, 1, 2)
    with split(Dimension.X, [1,1,-1,1,1]):
        fill(roof_material["stairs_east"] if not reoriented else roof_material["stairs_south"])
        fill(roof_material["stairs_top_west"] if not reoriented else roof_material["stairs_top_north"])
        void()
        fill(roof_material["stairs_top_east"] if not reoriented else roof_material["stairs_top_south"])
        fill(roof_material["stairs_west"] if not reoriented else roof_material["stairs_north"])

@rule(constraint=Dimension.X == 3)
def gable_roof_end_ylayer():
    reoriented = orientation() != (0, 1, 2)
    with split(Dimension.X,[1,1,1]):
        fill(roof_material["stairs_east"] if not reoriented else roof_material["stairs_south"])
        fill(roof_material["slab_top"])
        fill(roof_material["stairs_west"] if not reoriented else roof_material["stairs_north"])

@rule(constraint=Dimension.X == 2)
def gable_roof_end_ylayer():
    reoriented = orientation() != (0, 1, 2)
    with split(Dimension.X,[1,1]):
        fill(roof_material["stairs_east"] if not reoriented else roof_material["stairs_south"])
        fill(roof_material["stairs_west"] if not reoriented else roof_material["stairs_north"])

@rule
def gable_roof_end_smaller():
    with split(Dimension.X, [1,-1,1]):
        void()
        gable_roof_end()
        void()

# I didn't know quite what to name this but this is the part of the house that isn't the roof
@rule
def house_structure():
    with split(Dimension.Y,[1,-1]):
        with split(Dimension.X, [1, -1, 1]):  
            void()
            with split(Dimension.Z, [1, -1, 1]):  
                void()
                with split(Dimension.X, [1, -1, 1]):  
                    with split(Dimension.Z, [1, -1, 1]):  
                        fill("minecraft:oak_log")
                        fill("minecraft:cobblestone")
                        fill("minecraft:oak_log")
                    with split(Dimension.Z, [1, -1, 1]):  
                        fill("minecraft:cobblestone")
                        fill("minecraft:oak_planks") if random.random() < 0.5 else fill("minecraft:spruce_planks")
                        fill("minecraft:cobblestone")
                    with split(Dimension.Z, [1, -1, 1]):  
                        fill("minecraft:oak_log")
                        fill("minecraft:cobblestone")
                        fill("minecraft:oak_log")
                void()
            void()
        with split(Dimension.Z,[1,-1,1]):
            # shrinking the space used by the structure so the roof hangs over
            void()
            with split(Dimension.X,[1,-1,1]):
                void()
                walls()
                void()
            void()

# oh, on the walls:
# right now it's pretty easy to create walls that are flat and without decoration
# what I've done here looks pretty decent but adding a bit of texture using buttons, trapdoors,.
# or using panes instead of solid glass, or planter boxes, or overhangs, or wall blocks/fence posts
# etc. would do a lot of heavy lifting to make the houses look better
# the issue is that doing a more complicated wall that has a layer that isn't just solid blocks is...
# cumbersome and would result in a lot of copy-and-paste code
# you'd need a different function for each direction basically
# not to mention dealing with different IDs for the blocks that need different IDs to face in a different direction
# I did ask Professor Eger for a way to reverse the direction of the evaluation of the grammar which would make this easier though
@rule
def walls():
    with split(Dimension.Z,[1,-1,1]):
        wall_front()
        wall_sides()
        wall_back()

# right now, the front wall (and therefore the door) always faces the same direction
# this could be randomized, or maybe one could add a parameter to choose the direction the door points
# and also maybe the position of the door could be provided to make it easier for linking roads to doors
@rule
def wall_front():
    door_with_wall(True)

@rule
def wall_back():
    windowed_wall(True)

## multiple versions for door on left side, right side, and middle as well as single and double doors
# single door, left side
@rule
def door_with_wall(cornered:bool = False):
    with reorient(z=Dimension.LARGEST,y=Dimension.Y):
        if cornered:
            with split(Dimension.Z,[1,1,3,1,-1,1,1]):
                fill(OAK_LOG)
                wall_filler()
                door_segment()
                wall_filler()
                window_segment()
                wall_filler()
                fill(OAK_LOG)
        else:
            with split(Dimension.Z,[1,3,1,-1,1]):
                wall_filler()
                door_segment()
                wall_filler()
                window_segment()
                wall_filler()

# single door, right side
@rule
def door_with_wall(cornered:bool = False):
    with reorient(z=Dimension.LARGEST,y=Dimension.Y):
        if cornered:
            with split(Dimension.Z,[1,1,-1,1,3,1,1]):
                fill(OAK_LOG)
                wall_filler()
                window_segment()
                wall_filler()
                door_segment()
                wall_filler()
                fill(OAK_LOG)
        else:
            with split(Dimension.Z,[1,-1,1,3,1]):
                wall_filler()
                window_segment()
                wall_filler()
                door_segment()
                wall_filler()

# double door, left side
@rule
def door_with_wall(cornered:bool = False):
    with reorient(z=Dimension.LARGEST,y=Dimension.Y):
        if cornered:
            with split(Dimension.Z,[1,1,4,1,-1,1,1]):
                fill(OAK_LOG)
                wall_filler()
                door_segment()
                wall_filler()
                window_segment()
                wall_filler()
                fill(OAK_LOG)
        else:
            with split(Dimension.Z,[1,4,1,-1,1]):
                wall_filler()
                door_segment()
                wall_filler()
                window_segment()
                wall_filler()

# double door, right side
@rule
def door_with_wall(cornered:bool = False):
    with reorient(z=Dimension.LARGEST,y=Dimension.Y):
        if cornered:
            with split(Dimension.Z,[1,1,-1,1,4,1,1]):
                fill(OAK_LOG)
                wall_filler()
                window_segment()
                wall_filler()
                door_segment()
                wall_filler()
                fill(OAK_LOG)
        else:
            with split(Dimension.Z,[1,-1,1,4,1]):
                wall_filler()
                window_segment()
                wall_filler()
                door_segment()
                wall_filler()

# single door, center
@rule(constraint=Dimension.Z % 2 == 1)
def door_with_wall(cornered:bool = False):
    with reorient(z=Dimension.LARGEST,y=Dimension.Y):
        if cornered:
            with split(Dimension.Z,[1,1,-1,1,3,1,-1,1,1]):
                fill(OAK_LOG)
                wall_filler()
                window_segment()
                wall_filler()
                door_segment()
                wall_filler()
                window_segment()
                wall_filler()
                fill(OAK_LOG)
        else:
            with split(Dimension.Z,[1,-1,1,4,1,-1,1]):
                wall_filler()
                window_segment()
                wall_filler()
                door_segment()
                wall_filler()
                window_segment()
                wall_filler()

# double door, center
@rule(constraint=Dimension.Z % 2 == 0)
def door_with_wall(cornered:bool = False):
    with reorient(z=Dimension.LARGEST,y=Dimension.Y):
        if cornered:
            with split(Dimension.Z,[1,1,-1,1,4,1,-1,1,1]):
                fill(OAK_LOG)
                wall_filler()
                window_segment()
                wall_filler()
                door_segment()
                wall_filler()
                window_segment()
                wall_filler()
                fill(OAK_LOG)
        else:
            with split(Dimension.Z,[1,-1,1,4,1,-1,1]):
                wall_filler()
                window_segment()
                wall_filler()
                door_segment()
                wall_filler()
                window_segment()
                wall_filler()

# todo: make this a door instead of empty space
# also maybe decorate it a tad more
@rule
def door_segment():
    door_amount = 2 if Dimension.Z % 2 == 0 else 1
    with split(Dimension.Z,[-1,door_amount,-1]):
        wall_filler()
        with split(Dimension.Y,[1,1,-1]):
            fill("minecraft:spruce_door[half=lower,facing=north,hinge=left]")
            fill("minecraft:spruce_door[half=upper,facing=north,hinge=left]")
            fill()
        wall_filler()

@rule
def windowed_wall(cornered:bool=False):
    with reorient(z=Dimension.LARGEST,y=Dimension.Y):
        # cornered option adds (currently: oak logs) to the corners; use for front and back walls
        if cornered:
            with split(Dimension.Z,[1,1,-1,1,1]):
                fill(OAK_LOG)
                wall_filler()
                window_segment()
                wall_filler()
                fill(OAK_LOG)
        else:
            with split(Dimension.Z,[1,-1,1]):
                wall_filler()
                window_segment()
                wall_filler()


@rule
def wall_sides():
    with split(Dimension.X,[1,-1,1]):
        windowed_wall()
        with reorient(x=Dimension.Z):
            MakeHouseInterior.room()
        windowed_wall()

@rule(constraint=Constraint.ELSE)
def window_segment():
    window_filler()

@rule(constraint=Constraint.ALL(Dimension.Z > WINDOW_MAX_SIZE, Dimension.Z <= 2 * WINDOW_MAX_SIZE + 1, Dimension.Z % 2 == 1))
def window_segment():
    with reorient(z=Dimension.LARGEST,y=Dimension.Y):
        with split(Dimension.Z,[-1,1,-1]):
            window_segment()
            wall_filler()
            window_segment()

@rule(constraint=Constraint.ANY(Dimension.Z > 2 * WINDOW_MAX_SIZE + 1))
def window_segment():
    with reorient(z=Dimension.LARGEST,y=Dimension.Y):
        with split(Dimension.Z,[WINDOW_MAX_SIZE,1,-1,1,WINDOW_MAX_SIZE]):
            window_filler()
            wall_filler()
            window_segment()
            wall_filler()
            window_filler()

@rule
def wall_filler():
    with split(Dimension.Y,[1,-1]):
        fill()
        fill()

@rule
def window_filler():
    with split(Dimension.Y,[1,-1,1]):
        fill()
        fill(GLASS)
        fill()


# come to think of it I never made a different ceiling or floor layer
# could probably add that so your floor isn't just grass or whatever
@rule
def house():
    with split(Dimension.Y,[-1,-1]):
        house_structure()
        roof()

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
        
        global roof_material
        roof_material = _OAK_PLANKS if random.random() < .5 else _SPRUCE_PLANKS
        if sc is not None:
            house()

export = {
    "name": "Make House",  # the name of the plugin
    "operation": performOperation,  # the actual function to call when running the plugin
}