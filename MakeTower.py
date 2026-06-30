from amulet.api.selection import SelectionGroup, SelectionBox
from amulet.api.block      import Block
from GrammarBox            import BoundingBox
from MCSplitGrammar        import (
    rule,
    split,
    void,
    fill,
    start_symbol,
    Dimension,
    clearrules,
    Constraint,
)

clearrules(__file__)

weight = 1

FLOOR_MATERIAL        = "minecraft:spruce_planks"
WALL_MATERIAL         = "minecraft:stone_bricks"
CRACKED_WALL_MATERIAL = "minecraft:cracked_stone_bricks"
FOUNDATION_MATERIAL   = "minecraft:cobblestone"
LADDER_MATERIAL       = "minecraft:ladder[facing=north]"
CRENEL_MATERIAL       = "minecraft:stone"
SLAB_MATERIAL         = "minecraft:stone_brick_slab"
FENCE_MATERIAL        = "minecraft:stone_brick_wall"
DOOR_LOWER_MATERIAL   = "minecraft:spruce_door[half=lower,hinge=left,facing=north]"
DOOR_UPPER_MATERIAL   = "minecraft:spruce_door[half=upper,hinge=left,facing=north]"

@rule
def fill_random_wall():
    cols_x = split(Dimension.X, [1], repeat=True)
    while cols_x:
        cols_z = split(Dimension.Z, [1], repeat=True)
        while cols_z:
            rows_y = split(Dimension.Y, [1], repeat=True)
            while rows_y:
                wall_block()

@rule(probability=3)
def wall_block():
    fill(WALL_MATERIAL)

@rule(probability=1)
def wall_block():
    fill("minecraft:cracked_stone_bricks")
    
def tower():
    if Dimension.X % 2 == 0:
        with split(Dimension.X, [1, -1]):
            void()
            tower()
        return

    if Dimension.Z % 2 == 0:
        with split(Dimension.Z, [1, -1]):
            void()
            tower()
        return

    with split(Dimension.Y, [1, 2, -1, 4]):
        
        with split(Dimension.X, [1, 1, -1, 1, 1]):
            void()
            with split(Dimension.Z, [1, -1, 1]):
                void()
                fill(FOUNDATION_MATERIAL)
                void()
            with split(Dimension.Z, [1, 1, -1, 1, 1]):
                void()
                with split(Dimension.X, [-1, 1, -1]):
                    fill(FOUNDATION_MATERIAL)
                    fill("minecraft:cobblestone_stairs[facing=south]")
                    fill(FOUNDATION_MATERIAL)
                fill(FLOOR_MATERIAL)
                fill(FOUNDATION_MATERIAL)
                void()
            with split(Dimension.Z, [1, -1, 1]):
                void()
                fill(FOUNDATION_MATERIAL)
                void()
            void()

        with split(Dimension.X, [1, -1, 1]):
            void()
            with split(Dimension.Z, [1, -1, 1]):
                entrance_frame() 
                foundation()
                void()
            void()

        with split(Dimension.X, [1, -1, 1]):
            void()
            with split(Dimension.Z, [1, -1, 1]):
                entrance_roof() 
                shaft()
                void()
            void()

        top_section()

@rule
def foundation():
    with split(Dimension.X, [1, -1, 1]):
        fill(FOUNDATION_MATERIAL)
        with split(Dimension.Z, [1, -1, 1]):
            foundation_door_wall() 
            foundation_interior()
            fill(FOUNDATION_MATERIAL)
        fill(FOUNDATION_MATERIAL)

@rule
def shaft():
    with split(Dimension.X, [1, -1, 1]):
        with split(Dimension.Z, [1, -1, 1]):
            void()
            fill_random_wall()
            void()

        with split(Dimension.Z, [1, -1, 1]):
            shaft_front_back_wall()
            hollow_with_pillar()
            shaft_front_back_wall()

        with split(Dimension.Z, [1, -1, 1]):
            void()
            fill_random_wall()
            void()

def cornice():
    with split(Dimension.X, [1, -1, 1]):

        with split(Dimension.Z, [1, -1, 1]):
            void()
            fill(WALL_MATERIAL)
            void()

        with split(Dimension.Z, [1, -1, 1]):
            fill(WALL_MATERIAL)
            shaft()
            fill(WALL_MATERIAL)
            
        with split(Dimension.Z, [1, -1, 1]):
            void()
            fill(WALL_MATERIAL)
            void()

@rule
def top_section():
    with split(Dimension.Y, [1, 1, 1, 1]):
        cornice()
        floor_with_hole()
        battlements()
        slab_layer()

@rule
def slab_layer():
    with split(Dimension.X, [1, -1, 1]):
        # Left corner
        with split(Dimension.Z, [1, -1, 1]):
            void()
            slab_crenels_z()
            void()
        # Front/back center
        with split(Dimension.Z, [1, -1, 1]):
            slab_crenels_x()
            void()
            slab_crenels_x()
        # Right corner
        with split(Dimension.Z, [1, -1, 1]):
            void()
            slab_crenels_z()
            void()

@rule
def slab_crenels_x():
    pieces = split(Dimension.X, [1, 1], repeat=True)
    toggle = True
    while pieces:
        if toggle:
            fill(SLAB_MATERIAL)
        else:
            void()
        toggle = not toggle

@rule
def slab_crenels_z():
    pieces = split(Dimension.Z, [1, 1], repeat=True)
    toggle = True
    while pieces:
        if toggle:
            fill(SLAB_MATERIAL)
        else:
            void()
        toggle = not toggle

@rule
def entrance_frame():
    with split(Dimension.X, [-1, 3, -1]):
        void() 
        with split(Dimension.Y, [2, -1]):
            with split(Dimension.X, [1, 1, 1]):
                fill(FENCE_MATERIAL)
                void() 
                fill(FENCE_MATERIAL)
            void()
        void() 

@rule
def entrance_roof():
    with split(Dimension.Y, [1, -1]): 
        with split(Dimension.X, [-1, 3, -1]):
            void()
            fill(SLAB_MATERIAL)
            void()
        void()

@rule
def foundation_door_wall():
    with split(Dimension.X, [-1, 1, -1]):
        fill(FOUNDATION_MATERIAL)
        place_door()
        fill(FOUNDATION_MATERIAL)

@rule
def place_door():
    with split(Dimension.Y, [1, 1]):
        fill(DOOR_LOWER_MATERIAL)
        fill(DOOR_UPPER_MATERIAL)

@rule
def foundation_interior():
    with split(Dimension.X, [-1, 1, -1]):
        void()
        with split(Dimension.Z, [-1, 1, 1, -1]):
            void()
            ladder_column()
            pillar_column()
            void()
        void()

@rule
def shaft_front_back_wall():
    with split(Dimension.Y, [1, -1]):
        fill_random_wall()
        alternating_window_wall()

@rule
def alternating_window_wall():
    pieces = split(Dimension.Y, [1, 2], repeat=True)
    while pieces:
        with split(Dimension.X, [-1, 1, -1]):
            fill_random_wall()
            void()
            fill_random_wall()
        fill_random_wall()

@rule
def hollow_with_pillar():
    with split(Dimension.X, [-1, 1, -1]):
        void()
        with split(Dimension.Z, [-1, 1, 1, -1]):
            void()
            ladder_column()
            pillar_column()
            void()
        void()

@rule
def pillar_column():
    fill(WALL_MATERIAL)

@rule
def ladder_column():
    fill(LADDER_MATERIAL)

@rule
def floor_with_hole():
    with split(Dimension.X, [1, -1, 1, -1,  1]):
        with split(Dimension.Z, [1, -1, 1]):
            void()
            fill(WALL_MATERIAL)
            void()

        fill(WALL_MATERIAL)
        floor_center_strip()
        fill(WALL_MATERIAL)

        with split(Dimension.Z, [1, -1, 1]):
            void()
            fill(WALL_MATERIAL)
            void()
@rule
def floor_center_strip():
    with split(Dimension.Z, [-1, 2, -1, 1]):
        fill(WALL_MATERIAL)
        with split(Dimension.Z, [1, 1]):
            ladder_column()
            pillar_column()
        fill(WALL_MATERIAL)
        fill(WALL_MATERIAL)

@rule(constraint=Dimension.X % 2 == 0)
def crenels_x():
    pieces = split(Dimension.X, [1, 1], repeat=True)
    while pieces:
        fill(CRENEL_MATERIAL)
        void()

@rule(constraint=Constraint.ELSE)
def crenels_x():
    with split(Dimension.X, [-1, 1]):
        crenels_x()
        fill(CRENEL_MATERIAL)

@rule(constraint=Dimension.Z % 2 == 0)
def crenels_z():
    pieces = split(Dimension.Z, [1, 1], repeat=True)
    while pieces:
        fill(CRENEL_MATERIAL)
        void()

@rule(constraint=Constraint.ELSE)
def crenels_z():
    with split(Dimension.Z, [-1, 1]):
        crenels_z()
        fill(CRENEL_MATERIAL)

def battlements():
    with split(Dimension.X, [1, -1, 1]):
        with split(Dimension.Z, [1, -1, 1]):
            void()
            crenels_z()
            void()

        with split(Dimension.Z, [1, -1, 1]):
            crenels_x()
            void()
            crenels_x()

        with split(Dimension.Z, [1, -1, 1]):
            void()
            crenels_z()
            void()

def performOperation(world: "BaseLevel", dimension, selection_group: SelectionGroup, options: dict):
    if len(selection_group.selection_boxes) != 1:
        print("Please select only one box.")
        return

    selection_box = selection_group.selection_boxes[0]
    bounding_box = BoundingBox(selection_box.min, selection_box.shape)

    start_symbol(bounding_box, world, dimension)
    tower()

export = {
    "name": "Make Tower",
    "operation": performOperation,
}
