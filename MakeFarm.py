# Python-specific imports
import random

# Amulet-specific imports
from amulet.api.selection import SelectionGroup
from GrammarBox import BoundingBox

# Grammar-specific imports
from MCSplitGrammar import rule, split, void, fill, start_symbol, Dimension, clearrules, Constraint, reorient

clearrules(__file__)

@rule
def farm():
    stoneFarm() if random.random() < .5 else woodFarm()

@rule     
def stoneFarm():
    with split(Dimension.Y, [1, 1, 1,-1]): # Split vertically (bottom, middle, top)
        with split(Dimension.X,[1,-1,1,-1,1]):
            with split(Dimension.Z,[1,-1,1]):
                fill("minecraft:oak_log")
                fill("minecraft:stone_bricks")
                fill("minecraft:oak_log")
            with split(Dimension.Z, [1,-1,1]):
                fill("minecraft:stone_bricks")
                fill("minecraft:farmland[moisture=7]")
                fill("minecraft:stone_bricks")
            with split(Dimension.Z, [1,-1,1]):
                    fill("minecraft:oak_log")
                    fill("minecraft:water")
                    fill("minecraft:oak_log")
            with split(Dimension.Z, [1,-1,1]):
                fill("minecraft:stone_bricks")
                fill("minecraft:farmland[moisture=7]")
                fill("minecraft:stone_bricks")
            with split(Dimension.Z,[1,-1,1]):
                fill("minecraft:oak_log")
                fill("minecraft:stone_bricks")
                fill("minecraft:oak_log")
        # In the middle layer, we build the walls
        with split(Dimension.X,[1,-1,1,-1,1]):
            with split(Dimension.Z,[1,-1,1]):
                fill("minecraft:stone_brick_wall")
                void()
                fill("minecraft:stone_brick_wall")
            with split(Dimension.Z, [1,-1,1]):
                void()
                fill("minecraft:wheat[age=7]")
                void()
            with split(Dimension.Z, [1,-1,1]):
                fill("minecraft:stone_brick_wall")
                fill("minecraft:spruce_slab")
                # fill("minecraft:composter")
                # fill("minecraft:spruce_slab")
                fill("minecraft:stone_brick_wall")
            with split(Dimension.Z, [1,-1,1]):
                void()
                fill("minecraft:wheat[age=7]")
                void()
            with split(Dimension.Z,[1,-1,1]):
                fill("minecraft:stone_brick_wall")
                void()
                fill("minecraft:stone_brick_wall")
        with split(Dimension.X,[1,-1,1,-1,1]):
            with split(Dimension.Z,[1,-1,1]):
                fill("minecraft:lantern")
                void()
                fill("minecraft:lantern")
            void()
            with split(Dimension.Z, [1,-1,1]):
                fill("minecraft:lantern")
                void()
                fill("minecraft:lantern")
            void()
            with split(Dimension.Z,[1,-1,1]):
                fill("minecraft:lantern")
                void()
                fill("minecraft:lantern")
        void()

@rule
def woodFarm():
    with split(Dimension.Y, [1, 1, 1, -1]): 
        with split(Dimension.Z, [1, -1, 1]):
            fill("minecraft:coarse_dirt")
            with split(Dimension.X, [1, -1, 1]):
                fill("minecraft:coarse_dirt")
                pieces = split(Dimension.X, [1, 1], repeat=True)
                while pieces:
                    fill("minecraft:water")
                    fill("minecraft:farmland[moisture=7]")   
                fill("minecraft:coarse_dirt")             
            fill("minecraft:coarse_dirt")
        with split(Dimension.X, [1, -1, 1]):
            with reorient(x=Dimension.Z):
                with split(Dimension.X, [1, -1, 1]):
                    fill("minecraft:spruce_fence[south=true,east=true]")  
                    fill("minecraft:spruce_fence[north=true,south=true]")
                    fill("minecraft:spruce_fence[north=true,east=true]")  
            with split(Dimension.Z, [1, -1, 1]):
                fill("minecraft:spruce_fence[east=true,west=true]")
                pieces = split(Dimension.X, [1, 1], repeat=True)
                while pieces:
                    fill("minecraft:spruce_slab")
                    fill("minecraft:wheat[age=7]")
                fill("minecraft:spruce_fence[east=true,west=true]")
            with reorient(x=Dimension.Z):
                with split(Dimension.X, [1, -1, 1]):
                    fill("minecraft:spruce_fence[south=true,west=true]")   
                    fill("minecraft:spruce_fence[north=true,south=true]")
                    fill("minecraft:spruce_fence[north=true,west=true]")  
        with split(Dimension.X, [1, -1, 1]):
            with reorient(x=Dimension.Z):
                with split(Dimension.X, [1, -1, 1]):
                    fill("minecraft:torch")  
                    void()
                    fill("minecraft:torch")  
            void()
            with reorient(x=Dimension.Z):
                with split(Dimension.X, [1, -1, 1]):
                    fill("minecraft:torch")  
                    void()
                    fill("minecraft:torch")   
        void()

def performOperation(world, dim, selection_group, options):
    box = selection_group.selection_boxes[0]
    sc = start_symbol(BoundingBox(box.min, box.shape), world, dim)
    if sc is not None:
        farm() 

export = {
    "name": "Make Farm",
    "operation": performOperation,
}