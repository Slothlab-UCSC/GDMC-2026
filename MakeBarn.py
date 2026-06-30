# MakeBarn.py

# add animal spawner underneath ground

from amulet.api.selection import SelectionGroup
from amulet.api.block import Block
from GrammarBox import BoundingBox

from MCSplitGrammar import rule, split, reorient, fill, start_symbol, Dimension, Constraint, clearrules, orientation, Gradient

clearrules(__file__)

AIR = 0
OAK_LOG = "minecraft:oak_log"
OAK_LOG_X = Block.from_string_blockstate("minecraft:oak_log[axis=x]")
STONE_GRADIENT = Gradient("minecraft:cobblestone", "minecraft:stone_bricks", "minecraft:gravel", method="bezier", direction="y")
STAIRS_N_BOT = Block.from_string_blockstate("minecraft:spruce_stairs[facing=north,half=bottom]")
STAIRS_S_BOT = Block.from_string_blockstate("minecraft:spruce_stairs[facing=south,half=bottom]")
STAIRS_W_BOT = Block.from_string_blockstate("minecraft:spruce_stairs[facing=west,half=bottom]")
STAIRS_E_BOT = Block.from_string_blockstate("minecraft:spruce_stairs[facing=east,half=bottom]")
STAIRS_N_TOP = Block.from_string_blockstate("minecraft:spruce_stairs[facing=north,half=top]")
STAIRS_S_TOP = Block.from_string_blockstate("minecraft:spruce_stairs[facing=south,half=top]")
STAIRS_W_TOP = Block.from_string_blockstate("minecraft:spruce_stairs[facing=west,half=top]")
STAIRS_E_TOP = Block.from_string_blockstate("minecraft:spruce_stairs[facing=east,half=top]")
SLAB = "minecraft:spruce_slab"
FENCE_E_W = "minecraft:spruce_fence[east=true,west=true]"
FENCE_E_W_N = "minecraft:spruce_fence[east=true,west=true,north=true]"
FENCE_E_W_S = "minecraft:spruce_fence[east=true,west=true,south=true]"
FENCE_N_S = "minecraft:spruce_fence[north=true,south=true]"
FENCE_W = "minecraft:spruce_fence[east=false,west=true]"
FENCE_S_W = "minecraft:spruce_fence[south=true,west=true]"
FENCE_S_E = "minecraft:spruce_fence[south=true,east=true]"
FENCE_GATE = "minecraft:spruce_fence_gate"

SPRUCE_TRAPDOOR = Block.from_string_blockstate("minecraft:spruce_trapdoor[half=bottom]")
LANTERN_HANGING = Block.from_string_blockstate("minecraft:lantern[hanging=true]")
GLASS_PANE = "minecraft:glass_pane[east=true,west=true]"

GRASS = "minecraft:grass_block"
DIRT = "minecraft:dirt"
DIRT_PATH ="minecraft:dirt_path"

SPRUCE_PLANKS = Block.from_string_blockstate("minecraft:spruce_planks")
STRIPPED_SPRUCE = Block.from_string_blockstate("minecraft:stripped_spruce_log[axis=x]")

COW_SPAWNER = "minecraft:spawner{BlockEntityTag:{SpawnData:{id:'cow'}}}"
SHEEP_SPAWNER = "minecraft:spawner{BlockEntityTag:{SpawnData:{id:'sheep'}}}"

WHEAT = Block.from_string_blockstate("minecraft:hay_block[axis=y]")

# for the walls of the barn

# case: dimensions are even numbers
@rule(constraint=Constraint.ALL(8 <= Dimension.X, 8 <= Dimension.Z, 4 <= Dimension.Y, Dimension.Z % 2 == 0))
def walls():  
    with split(Dimension.X, [1, 1, -2, 1, 1, 1]):
        fill(AIR)
        with split(Dimension.Z, [1, -1, 1]):
            fill(OAK_LOG)
            fill(STONE_GRADIENT)
            fill(OAK_LOG)
        with split(Dimension.Z, [1, -1, 1]):
            sidewalls()
            fencing()
            glasswalls()
        # front wall with gate entrance
        with split(Dimension.Y, [-1, 1]):
            with split(Dimension.Z, [1, -1, 1, 4, 1, -1, 1]):
                fill(OAK_LOG)
                fill(STONE_GRADIENT)
                fill(OAK_LOG)
                fill(AIR)
                fill(OAK_LOG)
                fill(STONE_GRADIENT)
                fill(OAK_LOG)
            with split(Dimension.Z, [-1]):
                fill(OAK_LOG)
        with split(Dimension.Y, [-1, 1]):
            with split(Dimension.Z, [1, -1, 1, 4, 1, -1, 1]):
                fill(AIR)
                fill(AIR)
                fill(FENCE_W)
                fill(AIR)
                fill(FENCE_W)
                fill(AIR)
                fill(AIR)
            with split(Dimension.Z, [1, -1, 1, 4, 1, -1, 1]):
                fill(AIR)
                fill(AIR)
                fill(OAK_LOG_X)
                fill(SPRUCE_TRAPDOOR)
                fill(OAK_LOG_X)
                fill(AIR)
                fill(AIR)
        with split(Dimension.Y, [-1, 1, 1]):
            fill(AIR)
            with split(Dimension.Z, [1, -1, 1, 4, 1, -1, 1]):
                fill(AIR)
                fill(AIR)
                fill(LANTERN_HANGING)
                fill(AIR)
                fill(LANTERN_HANGING)
                fill(AIR)
                fill(AIR)
            with split(Dimension.Z, [1, -1, 1, 4, 1, -1, 1]):
                fill(AIR)
                fill(AIR)
                fill(OAK_LOG_X)
                fill(AIR)
                fill(OAK_LOG_X)
                fill(AIR)
                fill(AIR)

# case: dimensions are odd numbers
# case isn't working, not being executed
@rule(constraint=Constraint.ALL(7 <= Dimension.X, 7 <= Dimension.Z, 4 <= Dimension.Y, Dimension.Z % 2 == 1))
def walls():  
    with split(Dimension.X, [1, 1, -1, 1, 1]):
        fill(AIR)
        with split(Dimension.Z, [1, -1, 1]):
            fill(OAK_LOG)
            fill(STONE_GRADIENT)
            fill(OAK_LOG)
        with split(Dimension.Z, [1, -1, 1]):
            sidewalls()
            fencing()
            glasswalls()
        # front wall with gate entrance
        with split(Dimension.Y, [-1, 1]):
            with split(Dimension.Z, [1, -1, 1, 3, 1, -1, 1]):
                fill(OAK_LOG)
                fill(STONE_GRADIENT)
                fill(OAK_LOG)
                fill(AIR)
                fill(OAK_LOG)
                fill(STONE_GRADIENT)
                fill(OAK_LOG)
            with split(Dimension.Z, [1, -1, 1]):
                fill(OAK_LOG)
                fill(STONE_GRADIENT)
                fill(OAK_LOG)
        fill(AIR)

@rule
def glasswalls():
    with split(Dimension.Y, [1, -1, 2]):
        with split(Dimension.X, [-1, 4, 1, 4, 1, 4, -1]):
            fill(STONE_GRADIENT)
            fill(GLASS_PANE)
            fill(STONE_GRADIENT)
            fill(GLASS_PANE)
            fill(STONE_GRADIENT)
            fill(GLASS_PANE)
            fill(STONE_GRADIENT)
        with split(Dimension.X, [-1, 4, 1, 4, 1, 4, -1]):
            fill(STONE_GRADIENT)
            fill(GLASS_PANE)
            fill(STONE_GRADIENT)
            fill(GLASS_PANE)
            fill(STONE_GRADIENT)
            fill(GLASS_PANE)
            fill(STONE_GRADIENT)
        fill(STONE_GRADIENT)

# side walls, walls with the open frames for gates
# running into issues with wall distribution, extra gaps in walls
# next implementation:
# 1. use repeat() logic to allocate AIR with 1 block cobblestone dividers
# 2. fill remaining blocks with cobblestone on each side
@rule
def sidewalls():
    with split(Dimension.Y, [1, -1, 2]):
        with split(Dimension.X, [-1, 4, 1, 4, 1, 4, -1]):
            fill(STONE_GRADIENT)
            fill(AIR)
            fill(STONE_GRADIENT)
            fill(AIR)
            fill(STONE_GRADIENT)
            fill(AIR)
            fill(STONE_GRADIENT)
        with split(Dimension.X, [-1, 4, 1, 4, 1, 4, -1]):
            fill(STONE_GRADIENT)
            fill(AIR)
            fill(STONE_GRADIENT)
            fill(AIR)
            fill(STONE_GRADIENT)
            fill(AIR)
            fill(STONE_GRADIENT)
        fill(STONE_GRADIENT)

# case: dimensions are even numbers
@rule(constraint=Constraint.ALL(12 <= Dimension.X, 8 <= Dimension.Z, 4 <= Dimension.Y, Dimension.X % 2 == 0))
def fencing():
    with split(Dimension.Y, [4]):
        with split(Dimension.Z, [-1, 1, 4, 1, -1]): # keep this
            with split(Dimension.X, [-1, 3, 1, 4, 1, 3, -1]):
                fill(AIR)
                fill(AIR)
                fill(FENCE_N_S)
                fill(AIR)
                fill(FENCE_N_S)
                fill(AIR)
                fill(AIR)
            with split(Dimension.X, [-1, 3, 1, 4, 1, 3, -1]):
                fill(FENCE_E_W)
                fill(FENCE_E_W)
                fill(FENCE_E_W_N)
                fill(FENCE_E_W)
                fill(FENCE_E_W_N)
                fill(FENCE_E_W)
                fill(FENCE_E_W)
            fill(AIR)                    
            with split(Dimension.X, [-1, 3, 1, 4, 1, 3, -1]):
                fill(FENCE_E_W)
                fill(FENCE_E_W)
                fill(FENCE_E_W_S)
                fill(FENCE_E_W)
                fill(FENCE_E_W_S)
                fill(FENCE_E_W)
                fill(FENCE_E_W)
            with split(Dimension.X, [-1, 3, 1, 4, 1, 3, -1]):
                fill(AIR)
                fill(AIR)
                fill(FENCE_N_S)
                fill(AIR)
                fill(FENCE_N_S)
                fill(AIR)
                fill(AIR)

@rule(constraint=Constraint.ELSE)
def fencing():
    with split(Dimension.Y, [4]):
        # split along the direction of the front wall
        # these are the two fences that go across the entire barn
        with split(Dimension.Z, [-1, 1, 3, 1, -1]): # keep this
            with split(Dimension.X, [-1, 3, 1, 3, 1, 3, -1]):
                fill(AIR)
                fill(AIR)
                fill(FENCE_N_S)
                fill(AIR)
                fill(FENCE_N_S)
                fill(AIR)
                fill(AIR)
            with split(Dimension.X, [-1, 3, 1, 3, 1, 3, -1]):
                fill(FENCE_E_W)
                fill(FENCE_E_W)
                fill(FENCE_E_W_N)
                fill(FENCE_E_W)
                fill(FENCE_E_W_N)
                fill(FENCE_E_W)
                fill(FENCE_E_W)
            fill(AIR)                    
            with split(Dimension.X, [-1, 3, 1, 3, 1, 3, -1]):
                fill(FENCE_E_W)
                fill(FENCE_E_W)
                fill(FENCE_E_W_S)
                fill(FENCE_E_W)
                fill(FENCE_E_W_S)
                fill(FENCE_E_W)
                fill(FENCE_E_W)
            with split(Dimension.X, [-1, 3, 1, 3, 1, 3, -1]):
                fill(AIR)
                fill(AIR)
                fill(FENCE_N_S)
                fill(AIR)
                fill(FENCE_N_S)
                fill(AIR)
                fill(AIR)

# roof
@rule
def roof():
    with reorient(x=Dimension.LARGEST, y=Dimension.Y):
        with split(Dimension.X, [1, -1, 1]):
            roof_end()
            roof_middle()
            roof_end()

@rule(constraint=Constraint.ALL(Dimension.X > 1,Dimension.Y > 1))
def roof_middle():
    with split(Dimension.Y, [1,-1]):
        roof_middle_ylayer()
        roof_middle_smaller()

@rule(constraint=Constraint.ANY(Dimension.Z == 1,Dimension.Y == 1))
def roof_middle():
    fill(SLAB)

@rule
def roof_middle_ylayer():
    reoriented = orientation() != (0, 1, 2)
    with split(Dimension.Z, [1,-1,1]):
        fill(STAIRS_S_BOT if not reoriented else STAIRS_E_BOT) 
        with split(Dimension.X, [1, -1, 1, 1]): # woah I actually got it right first try wooo
            fill(STONE_GRADIENT)
            fill(AIR)
            fill(STONE_GRADIENT)
            fill(AIR)
        fill(STAIRS_N_BOT if not reoriented else STAIRS_W_BOT)

@rule(constraint=Dimension.Z > 2)
def roof_middle_smaller():
    with split(Dimension.Z, [1,-1,1]):
        fill(AIR)
        roof_middle()
        fill(AIR)

@rule(constraint=Constraint.ELSE)
def roof_middle_smaller():
   fill(AIR)

@rule (constraint=Constraint.ALL(Dimension.Z > 1,Dimension.Y > 1))
def roof_end():
    with split(Dimension.Y, [1,-1]):
        roof_end_ylayer()
        roof_end_smaller()

@rule(constraint=Constraint.ANY(Dimension.Z == 1,Dimension.Y == 1))
def roof_end():
    fill(SLAB)

@rule(constraint=Dimension.Z == 3)
def roof_end_ylayer():
    reoriented = orientation() != (0, 1, 2)
    with split(Dimension.Z,[1,1,1]):
        fill(STAIRS_S_BOT if not reoriented else STAIRS_E_BOT)
        fill(SLAB)
        fill(STAIRS_N_BOT if not reoriented else STAIRS_W_BOT)

@rule(constraint=Dimension.Z == 2)
def roof_end_ylayer():
    reoriented = orientation() != (0, 1, 2)
    with split(Dimension.Z,[1,1]):
        fill(STAIRS_S_BOT if not reoriented else STAIRS_E_BOT)
        fill(STAIRS_N_BOT if not reoriented else STAIRS_W_BOT)

@rule(constraint=Constraint.ELSE)
def roof_end_ylayer():
    reoriented = orientation() != (0, 1, 2)
    with split(Dimension.Z, [1,1,-1,1,1]):
        fill(STAIRS_S_BOT if not reoriented else STAIRS_E_BOT)
        fill(STAIRS_N_TOP if not reoriented else STAIRS_W_TOP)
        fill(AIR)
        fill(STAIRS_S_TOP if not reoriented else STAIRS_E_TOP)
        fill(STAIRS_N_BOT if not reoriented else STAIRS_W_BOT)

@rule
def roof_end_smaller():
    with split(Dimension.Z, [1,-1,1]):
        fill(AIR)
        roof_end()
        fill(AIR)
        
@rule
def outside_fencing():
    # allocate 1 y for spawners
    # allocate 1 y for grass block
    with split(Dimension.Y, [1, -1]):
        # iterate in Z direction first, stop 1 block on the far right and make it face west
        with split(Dimension.X, [1, 1, -1, 1, 3]):
            fill(AIR)
            with split(Dimension.Z, [1, -1]):
                fill(FENCE_S_E)
                fill(FENCE_N_S)
            with split(Dimension.Z, [1, -1]):
                fill(FENCE_E_W)
                random_wheat()
            with split(Dimension.Z, [1, -1]):
                fill(FENCE_S_W)
                fill(FENCE_N_S)
            fill(AIR)
        fill(AIR)

@rule
def random_wheat():
    with split(Dimension.Z, [-1, -1]):
        cols_x = split(Dimension.X, [1], repeat=True)
        while cols_x:
            cols_z = split(Dimension.Z, [1], repeat=True)
            while cols_z:
                wheat_or_air()
        fill(AIR)

@rule(probability=1)
def wheat_or_air():
    fill(WHEAT)

@rule(probability=4)
def wheat_or_air():
    fill(AIR)

@rule
def fill_floor():
    with split(Dimension.X, [1, -1, 3]):
        fill(GRASS)
        cols_x = split(Dimension.X, [1], repeat=True)
        while cols_x:
            cols_z = split(Dimension.Z, [1], repeat=True)
            while cols_z:
                floor_block()
        fill(GRASS) # fill(AIR)

@rule(probability=1)
def floor_block():
    fill(SPRUCE_PLANKS)

@rule(probability=1)
def floor_block():
    fill(STRIPPED_SPRUCE)

@rule
def fill_outside_floor():
    with split(Dimension.X, [-1, 3]):
        cols_x = split(Dimension.X, [1], repeat=True)
        while cols_x:
            cols_z = split(Dimension.Z, [1], repeat=True)
            while cols_z:
                outside_floor_block()
        fill(GRASS) # fill(AIR)    

@rule(probability=3)
def outside_floor_block():
    fill(GRASS)

@rule(probability=1)
def outside_floor_block():
    fill(DIRT)

@rule(probability=1)
def outside_floor_block():
    fill(DIRT_PATH)

# take a look at this         
@rule
def barn():
    # with split(Dimension.Z, [-1, -1]):
    #     with split(Dimension.Y, [1, 1, -1]):
    #         with split(Dimension.X, [-1, 1, -1]):
    #             fill(AIR)
    #             with split(Dimension.Z, [-1, 1, -1, 1, -1]):
    #                 fill(AIR)
    #                 fill(COW_SPAWNER)
    #                 fill(AIR)
    #                 fill(SHEEP_SPAWNER)
    #                 fill(AIR)
    #             fill(AIR)
    #         fill_outside_floor()
    #         outside_fencing()
    #     with split(Dimension.Y,[1, 1, -1, -1]):
    #         fill(AIR)
    #         fill_floor()
    #         walls()
    #         roof()
    with split(Dimension.Z, [-1, -1]):
        with split(Dimension.Y, [1, -1]):
            fill_outside_floor()
            outside_fencing()
        with split(Dimension.Y,[1, -1, -1]):
            fill_floor()
            walls()
            roof()

def performOperation(world, dim, selection_group, options):
    box = selection_group.selection_boxes[0]
    sc = start_symbol(BoundingBox(box.min, box.shape), world, dim)
    if sc is not None:
        barn()

export = {
    "name": "Make Barn",
    "operation": performOperation
}