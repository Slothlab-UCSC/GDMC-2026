# Python-specific imports
import random

# Amulet-specific imports
from amulet.api.selection import SelectionGroup
from amulet.api.block import Block
from GrammarBox import BoundingBox

# Grammar-specific imports
from MCSplitGrammar import rule, split, void, fill, start_symbol, Dimension, clearrules

clearrules(__file__)

# later implementation: instead of making the roof only out of slab, use stairs and slab or trapdoors
AIR = 0
BRICK = "minecraft:stone_bricks"
BRICK_WALL = "minecraft:stone_brick_wall"
SPRUCE_SLAB = "minecraft:spruce_slab"
SPRUCE_TRAPDOOR = "minecraft:spruce_trapdoor[half=bottom]"
WATER = "minecraft:water"
FENCE = "minecraft:spruce_fence"

# selection box needs to be minimum 3x3 blocks and divisible by 3
@rule
def floorplan():
    with split(Dimension.Y, [1, -1]):
        with split(Dimension.X, [1, -1, 1]):
            fill(BRICK)
            with split(Dimension.Z, [1, -1, 1]):
                fill(BRICK)
                fill(WATER)
                fill(BRICK)
            fill(BRICK)
        fill(AIR)

@rule
def stonewall():
    with split(Dimension.Y, [1, -1]):
        with split(Dimension.X, [1, -1, 1]):
            with split(Dimension.Z, [1, -1, 1]):
                fill(BRICK_WALL)
                fill(AIR)
                fill(BRICK_WALL)
            fill(AIR)
            with split(Dimension.Z, [1, -1, 1]):
                fill(BRICK_WALL)
                fill(AIR)
                fill(BRICK_WALL)
        fill(AIR)

@rule
def fence():
    with split(Dimension.Y, [-1, 1]):
        with split(Dimension.X, [1, -1, 1]):
            with split(Dimension.Z, [1, -1, 1]):
                fill(FENCE)
                fill(AIR)
                fill(FENCE)
            with split(Dimension.Z, [1, -1, 1]):
                fill(AIR)
                fill(AIR)
                fill(AIR)
            with split(Dimension.Z, [1, -1, 1]):
                fill(FENCE)
                fill(AIR)
                fill(FENCE)
        fill(SPRUCE_SLAB) if random.random() < .5 else fill(SPRUCE_TRAPDOOR)

@rule
def well():
    with split(Dimension.Y, [1, 1, -1]):
        floorplan()
        stonewall()
        fence()

def performOperation(world, dim, selection_group, options):
    box = selection_group.selection_boxes[0]
    sc = start_symbol(BoundingBox(box.min, box.shape), world, dim)
    if sc is not None:
        well()

export = {
    "name": "Make Well",
    "operation": performOperation
}