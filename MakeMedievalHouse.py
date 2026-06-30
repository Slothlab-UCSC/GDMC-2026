import random

import MakeMedievalHouseInterior

# Amulet-specific imports
from amulet.api.selection import SelectionGroup, SelectionBox
from GrammarBox import BoundingBox
from amulet.api.block import Block

# Grammar-specific imports
from MCSplitGrammar import rule, split, reorient, void, fill, start_symbol, Dimension, Direction, Constraint, clearrules, orientation, Gradient

# This clears any previously loaded rules from this file, ensuring a clean slate on refresh
clearrules(__file__)


#Blocks

cobblestone = Block("minecraft", "cobblestone")
stone = Block("minecraft", "stone")
andesite = Block("minecraft", "andesite")
stone_bricks = Block("minecraft", "stone_bricks")
stripped_spruce_log_up = Block("minecraft", "stripped_spruce_log")
white_wool = Block("minecraft", "white_wool")
cobblestone_gradient = Gradient(cobblestone, stone, andesite, method="bezier", direction="y")

#Spruce Blockstates
spruce_planks = Block("minecraft", "spruce_planks")
spruce_slab = "minecraft:spruce_slab"
spruce_door_upper = Block.from_string_blockstate("minecraft:spruce_door[half=upper]")
spruce_door_lower = Block.from_string_blockstate("minecraft:spruce_door[half=lower]")
spruce_stairs_n_bottom = Block.from_string_blockstate("minecraft:spruce_stairs[facing=north,half=bottom]")
spruce_stairs_s_bottom = Block.from_string_blockstate("minecraft:spruce_stairs[facing=south,half=bottom]")
spruce_stairs_w_bottom = Block.from_string_blockstate("minecraft:spruce_stairs[facing=west,half=bottom]")
spruce_stairs_e_bottom = Block.from_string_blockstate("minecraft:spruce_stairs[facing=east,half=bottom]")
spruce_stairs_n_top = Block.from_string_blockstate("minecraft:spruce_stairs[facing=north,half=top]")
spruce_stairs_s_top = Block.from_string_blockstate("minecraft:spruce_stairs[facing=south,half=top]")
spruce_stairs_w_top = Block.from_string_blockstate("minecraft:spruce_stairs[facing=west,half=top]")
spruce_stairs_e_top = Block.from_string_blockstate("minecraft:spruce_stairs[facing=east,half=top]")

#Mangrove Blockstates
mangrove_planks = Block("minecraft", "mangrove_planks")
mangrove_slab = "minecraft:mangrove_slab"
mangrove_door_upper = Block.from_string_blockstate("minecraft:mangrove_door[half=upper]")
mangrove_door_lower = Block.from_string_blockstate("minecraft:mangrove_door[half=lower]")
mangrove_stairs_n_bottom = Block.from_string_blockstate("minecraft:mangrove_stairs[facing=north,half=bottom]")
mangrove_stairs_s_bottom = Block.from_string_blockstate("minecraft:mangrove_stairs[facing=south,half=bottom]")
mangrove_stairs_w_bottom = Block.from_string_blockstate("minecraft:mangrove_stairs[facing=west,half=bottom]")
mangrove_stairs_e_bottom = Block.from_string_blockstate("minecraft:mangrove_stairs[facing=east,half=bottom]")
mangrove_stairs_n_top = Block.from_string_blockstate("minecraft:mangrove_stairs[facing=north,half=top]")
mangrove_stairs_s_top = Block.from_string_blockstate("minecraft:mangrove_stairs[facing=south,half=top]")
mangrove_stairs_w_top = Block.from_string_blockstate("minecraft:mangrove_stairs[facing=west,half=top]")
mangrove_stairs_e_top = Block.from_string_blockstate("minecraft:mangrove_stairs[facing=east,half=top]")


#Cobblestone Blockstates
cobblestone_stairs_n_bottom = Block.from_string_blockstate("minecraft:cobblestone_stairs[facing=north,half=bottom]")
cobblestone_stairs_s_bottom = Block.from_string_blockstate("minecraft:cobblestone_stairs[facing=south,half=bottom]")
cobblestone_stairs_w_bottom = Block.from_string_blockstate("minecraft:cobblestone_stairs[facing=west,half=bottom]")
cobblestone_stairs_e_bottom = Block.from_string_blockstate("minecraft:cobblestone_stairs[facing=east,half=bottom]")
cobblestone_stairs_n_top = Block.from_string_blockstate("minecraft:cobblestone_stairs[facing=north,half=top]")
cobblestone_stairs_s_top = Block.from_string_blockstate("minecraft:cobblestone_stairs[facing=south,half=top]")
cobblestone_stairs_w_top = Block.from_string_blockstate("minecraft:cobblestone_stairs[facing=west,half=top]")
cobblestone_stairs_e_top = Block.from_string_blockstate("minecraft:cobblestone_stairs[facing=east,half=top]")

#Stone Brick Blockstates
stone_brick_stairs_n_bottom = Block.from_string_blockstate("minecraft:stone_brick_stairs[facing=north,half=bottom]")
stone_brick_stairs_s_bottom = Block.from_string_blockstate("minecraft:stone_brick_stairs[facing=south,half=bottom]")
stone_brick_stairs_w_bottom = Block.from_string_blockstate("minecraft:stone_brick_stairs[facing=west,half=bottom]")
stone_brick_stairs_e_bottom = Block.from_string_blockstate("minecraft:stone_brick_stairs[facing=east,half=bottom]")
stone_brick_stairs_n_top = Block.from_string_blockstate("minecraft:stone_brick_stairs[facing=north,half=top]")
stone_brick_stairs_s_top = Block.from_string_blockstate("minecraft:stone_brick_stairs[facing=south,half=top]")
stone_brick_stairs_w_top = Block.from_string_blockstate("minecraft:stone_brick_stairs[facing=west,half=top]")
stone_brick_stairs_e_top = Block.from_string_blockstate("minecraft:stone_brick_stairs[facing=east,half=top]")

# Ladder Blockstate
ladder_south = Block.from_string_blockstate("minecraft:ladder[facing=south]")


WINDOW_MAX_SIZE = 1

# Material Blockstate Dictionary

_SPRUCE_PLANKS = {
    "block":spruce_planks,
    "slab":spruce_slab,
    "stairs_north_bottom":spruce_stairs_n_bottom,
    "stairs_south_bottom":spruce_stairs_s_bottom,
    "stairs_west_bottom":spruce_stairs_w_bottom,
    "stairs_east_bottom":spruce_stairs_e_bottom,
    "stairs_north_top":spruce_stairs_n_top,
    "stairs_south_top":spruce_stairs_s_top,
    "stairs_west_top":spruce_stairs_w_top,
    "stairs_east_top":spruce_stairs_e_top,
}

_MANGROVE_PLANKS = {
    "block":mangrove_planks,
    "slab":mangrove_slab,
    "stairs_north_bottom":mangrove_stairs_n_bottom,
    "stairs_south_bottom":mangrove_stairs_s_bottom,
    "stairs_west_bottom":mangrove_stairs_w_bottom,
    "stairs_east_bottom":mangrove_stairs_e_bottom,
    "stairs_north_top":mangrove_stairs_n_top,
    "stairs_south_top":mangrove_stairs_s_top,
    "stairs_west_top":mangrove_stairs_w_top,
    "stairs_east_top":mangrove_stairs_e_top,
}

# BIRCH
birch_planks = Block("minecraft", "birch_planks")
birch_slab = "minecraft:birch_slab"
birch_door_upper = Block.from_string_blockstate("minecraft:birch_door[half=upper]")
birch_door_lower = Block.from_string_blockstate("minecraft:birch_door[half=lower]")
birch_stairs_n_bottom = Block.from_string_blockstate("minecraft:birch_stairs[facing=north,half=bottom]")
birch_stairs_s_bottom = Block.from_string_blockstate("minecraft:birch_stairs[facing=south,half=bottom]")
birch_stairs_w_bottom = Block.from_string_blockstate("minecraft:birch_stairs[facing=west,half=bottom]")
birch_stairs_e_bottom = Block.from_string_blockstate("minecraft:birch_stairs[facing=east,half=bottom]")
birch_stairs_n_top = Block.from_string_blockstate("minecraft:birch_stairs[facing=north,half=top]")
birch_stairs_s_top = Block.from_string_blockstate("minecraft:birch_stairs[facing=south,half=top]")
birch_stairs_w_top = Block.from_string_blockstate("minecraft:birch_stairs[facing=west,half=top]")
birch_stairs_e_top = Block.from_string_blockstate("minecraft:birch_stairs[facing=east,half=top]")

_BIRCH_PLANKS = {
    "block": birch_planks,
    "slab": birch_slab,
    "stairs_north_bottom": birch_stairs_n_bottom,
    "stairs_south_bottom": birch_stairs_s_bottom,
    "stairs_west_bottom": birch_stairs_w_bottom,
    "stairs_east_bottom": birch_stairs_e_bottom,
    "stairs_north_top": birch_stairs_n_top,
    "stairs_south_top": birch_stairs_s_top,
    "stairs_west_top": birch_stairs_w_top,
    "stairs_east_top": birch_stairs_e_top,
}


# OAK
oak_planks = Block("minecraft", "oak_planks")
oak_slab = "minecraft:oak_slab"
oak_door_upper = Block.from_string_blockstate("minecraft:oak_door[half=upper]")
oak_door_lower = Block.from_string_blockstate("minecraft:oak_door[half=lower]")

oak_stairs_n_bottom = Block.from_string_blockstate("minecraft:oak_stairs[facing=north,half=bottom]")
oak_stairs_s_bottom = Block.from_string_blockstate("minecraft:oak_stairs[facing=south,half=bottom]")
oak_stairs_w_bottom = Block.from_string_blockstate("minecraft:oak_stairs[facing=west,half=bottom]")
oak_stairs_e_bottom = Block.from_string_blockstate("minecraft:oak_stairs[facing=east,half=bottom]")
oak_stairs_n_top = Block.from_string_blockstate("minecraft:oak_stairs[facing=north,half=top]")
oak_stairs_s_top = Block.from_string_blockstate("minecraft:oak_stairs[facing=south,half=top]")
oak_stairs_w_top = Block.from_string_blockstate("minecraft:oak_stairs[facing=west,half=top]")
oak_stairs_e_top = Block.from_string_blockstate("minecraft:oak_stairs[facing=east,half=top]")

_OAK_PLANKS = {
    "block": oak_planks,
    "slab": oak_slab,
    "stairs_north_bottom": oak_stairs_n_bottom,
    "stairs_south_bottom": oak_stairs_s_bottom,
    "stairs_west_bottom": oak_stairs_w_bottom,
    "stairs_east_bottom": oak_stairs_e_bottom,
    "stairs_north_top": oak_stairs_n_top,
    "stairs_south_top": oak_stairs_s_top,
    "stairs_west_top": oak_stairs_w_top,
    "stairs_east_top": oak_stairs_e_top,
}


# DARK OAK
dark_oak_planks = Block("minecraft", "dark_oak_planks")
dark_oak_slab = "minecraft:dark_oak_slab"
dark_oak_door_upper = Block.from_string_blockstate("minecraft:dark_oak_door[half=upper]")
dark_oak_door_lower = Block.from_string_blockstate("minecraft:dark_oak_door[half=lower]")
dark_oak_stairs_n_bottom = Block.from_string_blockstate("minecraft:dark_oak_stairs[facing=north,half=bottom]")
dark_oak_stairs_s_bottom = Block.from_string_blockstate("minecraft:dark_oak_stairs[facing=south,half=bottom]")
dark_oak_stairs_w_bottom = Block.from_string_blockstate("minecraft:dark_oak_stairs[facing=west,half=bottom]")
dark_oak_stairs_e_bottom = Block.from_string_blockstate("minecraft:dark_oak_stairs[facing=east,half=bottom]")
dark_oak_stairs_n_top = Block.from_string_blockstate("minecraft:dark_oak_stairs[facing=north,half=top]")
dark_oak_stairs_s_top = Block.from_string_blockstate("minecraft:dark_oak_stairs[facing=south,half=top]")
dark_oak_stairs_w_top = Block.from_string_blockstate("minecraft:dark_oak_stairs[facing=west,half=top]")
dark_oak_stairs_e_top = Block.from_string_blockstate("minecraft:dark_oak_stairs[facing=east,half=top]")

_DARK_OAK_PLANKS = {
    "block": dark_oak_planks,
    "slab": dark_oak_slab,
    "stairs_north_bottom": dark_oak_stairs_n_bottom,
    "stairs_south_bottom": dark_oak_stairs_s_bottom,
    "stairs_west_bottom": dark_oak_stairs_w_bottom,
    "stairs_east_bottom": dark_oak_stairs_e_bottom,
    "stairs_north_top": dark_oak_stairs_n_top,
    "stairs_south_top": dark_oak_stairs_s_top,
    "stairs_west_top": dark_oak_stairs_w_top,
    "stairs_east_top": dark_oak_stairs_e_top,
}


# minecraft:[roofmaterial]_stairs[facing=north][half=top]
ROOF_MATERIAL_OPTIONS = [
    _MANGROVE_PLANKS,
    _SPRUCE_PLANKS,
    _OAK_PLANKS,
    _DARK_OAK_PLANKS,
    _BIRCH_PLANKS,
    # add more material palettes here
]

# Randomizes Materials
roof_material = _SPRUCE_PLANKS
#floor_material = 
#wall_material = 


@rule
def medieval_house():
    global roof_material
    roof_material = random.choice(ROOF_MATERIAL_OPTIONS)
    with split(Dimension.Y,[-1, -1,1,-1]): # Split initial bounding box into fixed 2 block high foundation, middle part wall, top part roof
        foundation()
        wall_foundation()
        second_floor()
        roof()


@rule
def foundation():
    with split(Dimension.Z,[1,-1,1]): # Shrinking the space used by the structure so the roof hangs over
        void()
        with split(Dimension.X,[1,-1,1]):
            void()
            #floorplan()
            first_floor()
            void()
        void()        
    
@rule
def floorplan():
    #with split(Dimension.Y,[1,1,1]):
    #fill("minecraft:cobblestone")
    with split(Dimension.X,[1,-1,1]): # Ring of Cobblestone with Spruce Plank center flooring.
        fill(cobblestone)
        with split(Dimension.Z,[1,-1,1]):
            fill(cobblestone)
            fill("minecraft:spruce_planks")
            fill(cobblestone)
        fill(cobblestone)
    #void()

@rule
def first_floor():
    with split(Dimension.Z,[1,-1,1]): # Shrinking the space used by the structure so the roof hangs over
        void()
        with split(Dimension.X,[1,-1,1]):
            void()
            walls(True)
            void()
        void()

@rule
def wall_foundation():
    with split(Dimension.Z,[1,-1,1]): # Shrinking the space used by the structure so the roof hangs over
        void()
        with split(Dimension.X,[1,-1,1]):
            void()
            walls()
            void()
        void()
    
@rule
def walls(firstFloor:bool = False):
    if firstFloor:
        with split(Dimension.Z,[1,-1,1]):
            wall_front(True)
            wall_sides(True)
            wall_back(True)
    else:
        with split(Dimension.Z,[1,-1,1]):
            wall_front()
            wall_sides()
            wall_back()


@rule
def wall_front(firstFloor:bool = False):
    if firstFloor:
        with split(Dimension.Y,[1,-1]): 
            with split(Dimension.Z,[1,-1,1]):
                fill(stone_bricks)
                with split(Dimension.X,[1,-1,1]):
                    fill(stone_bricks)
                    void()
                    fill(stone_bricks)
                fill(stone_bricks)
            door_wall(True)
    else:
        with split(Dimension.Y,[1,-1]): 
            with split(Dimension.Z,[1,-1,1]):
                fill("minecraft:stripped_spruce_wood")
                with split(Dimension.X,[1,-1,1]):
                    fill("minecraft:stripped_spruce_wood")
                    void()
                    fill("minecraft:stripped_spruce_wood")
                fill("minecraft:stripped_spruce_wood")
            window_wall(True)

@rule
def ladder_segment():
    ladder_amount = 2 if Dimension.Z % 2 == 0 else 1
    with split(Dimension.Z,[-1,ladder_amount,-1]):
        with split(Dimension.Y,[-1,1]):
            void()
            fill(spruce_planks)
        with split(Dimension.X,[-1,1,-1]):
                void()
                fill("minecraft:ladder[facing=east]")
                void()
        with split(Dimension.Y,[-1,1]):
            void()
            fill(spruce_planks)

@rule
def wall_sides(firstFloor:bool = False):
    if firstFloor:
        with split(Dimension.Y,[1,-1]):
            with split(Dimension.X,[1,-1,1]):
                fill(stone_bricks)
                fill(spruce_planks)
                fill(stone_bricks)
            with split(Dimension.X,[1,1,-1,1]):
                window_wall(False, True)
                ladder_segment()
                MakeMedievalHouseInterior.room()
                window_wall(False, True)
    else:
        with split(Dimension.Y,[1,-1]):
            with split(Dimension.X,[1,1,1,-1,1]):
                fill("minecraft:stripped_spruce_wood")
                fill(spruce_planks)
                ladder_segment()
                fill(spruce_planks)
                fill("minecraft:stripped_spruce_wood")
            with split(Dimension.X,[1,-1,1]):
                window_wall(False)
                MakeMedievalHouseInterior.room()
                window_wall(False)

@rule
def wall_back(firstFloor:bool = False):
    if firstFloor:
        with split(Dimension.Y,[1,-1]): 
            fill("minecraft:stone_bricks")
            window_wall(True, True)
                        
    else:
        with split(Dimension.Y,[1,-1]): 
            fill("minecraft:stripped_spruce_wood")
            window_wall(True)
            
@rule
def door_wall(cornered:bool = False):
    with reorient(z=Dimension.LARGEST,y=Dimension.Y):
        if cornered:
            door_amount = 2 if Dimension.Z % 2 == 0 else 1
            with split(Dimension.Z,[1,1,door_amount,3,-1,3,1]):
                fill("minecraft:stone_bricks")
                fill(cobblestone_gradient)
                door_segment(True)
                fill(cobblestone_gradient)
                window_segment(True, True)
                fill(cobblestone_gradient)
                fill("minecraft:stone_bricks")
        else:
            with split(Dimension.Z,[1,1,1,-1,1]):
                fill(cobblestone)
                fill(cobblestone)
                door_segment()
                fill(cobblestone)
                fill(cobblestone)

@rule
def door_segment(firstFloor:bool = False):
    if firstFloor:
        with split(Dimension.Y,[1,1,-1]):
            fill(spruce_door_lower)
            fill(spruce_door_upper)
            fill(cobblestone)
    else:
        with split(Dimension.Y,[1,1,-1]):
            fill(spruce_door_lower)
            fill(spruce_door_upper)
            fill("minecraft:white_wool")
        


@rule
def window_wall(cornered:bool = False, firstFloor:bool = False):
        if firstFloor:
            with reorient(z=Dimension.LARGEST,y=Dimension.Y):
                if cornered:
                    with split(Dimension.Z,[1,1,-1,1,1]):
                        fill("minecraft:stone_bricks")
                        fill(cobblestone_gradient)
                        window_segment(True, True)
                        #fill(cobblestone)
                        fill(cobblestone_gradient)
                        fill("minecraft:stone_bricks")
                else:
                    with split(Dimension.Z,[1,1,-1,1,1]): 
                        fill(cobblestone_gradient)
                        fill(cobblestone_gradient)
                        #window_segment(False, True)
                        fill(cobblestone_gradient)
                        fill(cobblestone_gradient)
                        fill(cobblestone_gradient)
        else:
            with reorient(z=Dimension.LARGEST,y=Dimension.Y):
                if cornered:
                    with split(Dimension.Z,[1,1,-1,1,1]):
                        fill("minecraft:stripped_spruce_wood")
                        fill("minecraft:white_wool")
                        window_segment(True)
                        fill("minecraft:white_wool")
                        fill("minecraft:stripped_spruce_wood")
                else:
                    with split(Dimension.Z,[1,1,-1,1,1]): 
                        fill("minecraft:white_wool")
                        fill("minecraft:white_wool")
                        window_segment(False)
                        fill("minecraft:white_wool")
                        fill("minecraft:white_wool")

@rule(constraint=Constraint.ELSE)
def window_segment(facing_forward:bool = True, firstFloor:bool = False):
    window_filler(facing_forward,firstFloor)
                   
                   

@rule(constraint=Constraint.ALL(Dimension.Z > WINDOW_MAX_SIZE, Dimension.Z <= 2 * WINDOW_MAX_SIZE + 1, Dimension.Z % 2 == 1))
def window_segment(facing_forward:bool = True, firstFloor:bool = False):
    with reorient(z=Dimension.LARGEST,y=Dimension.Y):
        with split(Dimension.Z,[-1,1,-1]):
            window_segment(facing_forward, firstFloor)
            wall_filler(firstFloor)
            window_segment(facing_forward, firstFloor)

@rule(constraint=Constraint.ANY(Dimension.Z > 2 * WINDOW_MAX_SIZE + 1))
def window_segment(facing_forward:bool = True, firstFloor:bool = False):
    with reorient(z=Dimension.LARGEST,y=Dimension.Y):
        with split(Dimension.Z,[WINDOW_MAX_SIZE,1,-1,1,WINDOW_MAX_SIZE]):
            window_filler(facing_forward, firstFloor)
            wall_filler(firstFloor)
            window_segment(facing_forward, firstFloor)
            wall_filler(firstFloor)
            window_filler(facing_forward, firstFloor)
            
    
@rule
def window_filler(facing_forward:bool = True, firstFloor:bool = False):
    if firstFloor:
        if facing_forward:
            spruce_fence = "minecraft:spruce_fence[east=true,west=true]"
        else: 
            spruce_fence = "minecraft:spruce_fence[north=true,south=true]" 
        with split(Dimension.Y,[1,2,-1]):
            fill(cobblestone_gradient)
            fill(spruce_fence)
            fill(cobblestone_gradient)
    else:
        if facing_forward:
            spruce_fence = "minecraft:spruce_fence[east=true,west=true]"
        else: 
            spruce_fence = "minecraft:spruce_fence[north=true,south=true]" 
        with split(Dimension.Y,[1,2,-1]):
            fill("minecraft:white_wool")
            fill(spruce_fence)
            fill("minecraft:white_wool")

@rule
def wall_filler(firstFloor:bool = False):
    if firstFloor:
        fill(cobblestone_gradient)
    else:
        fill("minecraft:white_wool")

@rule
def second_floor():
    with split(Dimension.Z,[1,-1,1]): # Shrinking the space used by the structure so the roof hangs over
        void()
        with split(Dimension.X,[1,-1,1]):
            void()
            second_floorplan()
            void()
        void()

@rule
def second_floorplan():
    with split(Dimension.Z,[1,-1,1]):
        fill(stripped_spruce_log_up)
        with split(Dimension.X,[1,-1,1]):
            fill(stripped_spruce_log_up)
            fill(spruce_planks)
            fill(stripped_spruce_log_up)
        fill(stripped_spruce_log_up)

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

### All Parts in Simple Gable Roof 
@rule (constraint=Constraint.ALL(Dimension.X > 1,Dimension.Y > 1))
def gable_roof_end():
    with split(Dimension.Y, [1,-1]):
        gable_roof_end_ylayer()
        gable_roof_end_smaller()

@rule(constraint=Constraint.ANY(Dimension.X == 1,Dimension.Y == 1))
def gable_roof_end():
    fill("minecraft:stone_brick_slab")

@rule(constraint=Constraint.ALL(Dimension.X > 1,Dimension.Y > 1))
def gable_roof_middle(FirstLayer:bool = True):
    with split(Dimension.Y, [1,-1]):
        if FirstLayer:
            gable_roof_middle_ylayer(True)
            gable_roof_middle_smaller()
        else:
            gable_roof_middle_ylayer(False)
            gable_roof_middle_smaller()

@rule(constraint=Constraint.ANY(Dimension.X == 1,Dimension.Y == 1))
def gable_roof_middle(FirstLayer:bool = True):
    with split(Dimension.Y, [-1,1]):
        fill(stripped_spruce_log_up)
        fill(roof_material["slab"])

### All Rules in Gable Roof Middle
@rule
def gable_roof_middle_ylayer(FirstLayer:bool = True):
    reoriented = orientation() != (0, 1, 2)
    if FirstLayer:
        with split(Dimension.X, [1,1,-1,1,1]):
            fill(stone_brick_stairs_e_bottom if not reoriented else stone_brick_stairs_s_bottom)
            fill(stripped_spruce_log_up) 
            with split(Dimension.Z, [1,-1,1]):
                fill(white_wool)
                void()
                fill(white_wool)
            fill(stripped_spruce_log_up)
            fill(stone_brick_stairs_w_bottom if not reoriented else stone_brick_stairs_n_bottom)
    else: 
        with split(Dimension.X, [1,1,-1,1,1]):
            fill(roof_material["stairs_east_bottom"] if not reoriented else roof_material["stairs_south_bottom"])
            fill(stripped_spruce_log_up) 
            with split(Dimension.Z, [1,-1,1]):
                fill(white_wool)
                void()
                fill(white_wool)
            fill(stripped_spruce_log_up)
            fill(roof_material["stairs_west_bottom"] if not reoriented else roof_material["stairs_north_bottom"])
        

@rule(constraint=Dimension.X > 2)
def gable_roof_middle_smaller():
    with split(Dimension.X, [1,-1,1]):
        void()
        gable_roof_middle(False)
        void()

### All Rules in Gable Roof Ends
@rule(constraint=Constraint.ELSE)
def gable_roof_end_ylayer():
    reoriented = orientation() != (0, 1, 2)
    with split(Dimension.X, [1,1,-1,1,1]):
        fill(stone_brick_stairs_e_bottom if not reoriented else stone_brick_stairs_s_bottom)
        fill(stone_brick_stairs_w_top if not reoriented else stone_brick_stairs_n_top)
        void()
        fill(stone_brick_stairs_e_top if not reoriented else stone_brick_stairs_s_top)
        fill(stone_brick_stairs_w_bottom if not reoriented else stone_brick_stairs_n_bottom)

@rule(constraint=Dimension.X == 3)
def gable_roof_end_ylayer():
    reoriented = orientation() != (0, 1, 2)
    with split(Dimension.X,[1,1,1]):
        fill(stone_brick_stairs_e_bottom if not reoriented else stone_brick_stairs_s_bottom)
        fill("minecraft:stone_brick_slab")
        fill(stone_brick_stairs_w_top if not reoriented else stone_brick_stairs_n_top)

@rule(constraint=Dimension.X == 2)
def gable_roof_end_ylayer():
    reoriented = orientation() != (0, 1, 2)
    with split(Dimension.X,[1,1]):
        fill(stone_brick_stairs_e_bottom if not reoriented else stone_brick_stairs_s_bottom)
        fill(stone_brick_stairs_w_bottom if not reoriented else stone_brick_stairs_n_bottom)

@rule
def gable_roof_end_smaller():
    with split(Dimension.X, [1,-1,1]):
        void()
        gable_roof_end()
        void()
    
            




def performOperation(world: "BaseLevel", dim, selection_group: SelectionGroup, options: dict):
    box = selection_group.selection_boxes[0]
    bounding_box: BoundingBox = BoundingBox(box.min, box.shape)
    # Initialize the grammar system
    sc = start_symbol(bounding_box, world, dim)
    if sc is not None:
        checkFirstLayer = True
        medieval_house() # This calls your main rule!

# This dictionary tells Amulet the name to display in the operations list
export = {
    "name": "Make Medieval House", # This name will appear in the Amulet UI
    "operation": performOperation,
}