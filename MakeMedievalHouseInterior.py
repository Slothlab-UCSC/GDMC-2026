import random

# Amulet-specific imports
from amulet.api.selection import SelectionGroup
from GrammarBox import BoundingBox

# Grammar-specific imports
from MCSplitGrammar import rule, split, void, fill, start_symbol, Dimension, clearrules, Constraint, reorient

clearrules(__file__)

@rule(constraint=Constraint.ALL(Dimension.X > 3, Dimension.Z > 2))
def dining_table():
    with split(Dimension.Y, [1, 1, -1]):
        with split(Dimension.X, [1, -1, 1]):
            with split(Dimension.Z, [1, -1, 1]):
                fill("minecraft:jungle_fence")
                void()
                fill("minecraft:jungle_fence")
            void()
            with split(Dimension.Z, [1, -1, 1]):
                fill("minecraft:jungle_fence")
                void()
                fill("minecraft:jungle_fence")
        fill("minecraft:oak_slab")
        void()

@rule(constraint=(Dimension.X > 3))
def dining_table():
     with split(Dimension.Y, [1, 1, -1]):
         pieces = split(Dimension.X, [1, 1], repeat=True)
         while pieces:
             fill("minecraft:jungle_fence")
             void()
         fill("minecraft:oak_slab")
         void()

@rule(constraint=Constraint.ELSE)
def dining_table():
    with split(Dimension.Y, [1, 1, -1]):
        with split(Dimension.X, [-1, 1, -1]):
            void()
            with split(Dimension.Z, [-1, 1, -1]):
                void()
                fill("minecraft:jungle_fence")
                void()
            void()
        fill("minecraft:oak_slab")
        void()

@rule()
def side_table():
    with split(Dimension.X, [1, -1]):
        with split(Dimension.Z, [1, -1]):
            with split(Dimension.Y, [1, 1, -1]):
                fill("minecraft:jukebox")
                fill("minecraft:potted_poppy")
                void()
            void()
        void()

@rule()
def coffee_table():
    with split(Dimension.Y, [1, -1]):
        with split(Dimension.X, [-1, 1, 1, 1, -1]):
            void()
            with split(Dimension.Z, [-1, 1, 1, 1, -1]):
                void()
                fill("minecraft:oak_stairs[facing=south,half=top,shape=outer_left]")
                fill("minecraft:oak_stairs[facing=east,half=top]")
                fill("minecraft:oak_stairs[facing=north,half=top,shape=outer_right]")
                void()
            with split(Dimension.Z, [-1, 1, 1, 1, -1]):
                void()
                fill("minecraft:oak_stairs[facing=south,half=top]")
                fill("minecraft:bricks")
                fill("minecraft:oak_stairs[facing=north,half=top]")
                void()
            with split(Dimension.Z, [-1, 1, 1, 1, -1]):
                void()
                fill("minecraft:oak_stairs[facing=south,half=top,shape=outer_right]")
                fill("minecraft:oak_stairs[facing=west,half=top]")
                fill("minecraft:oak_stairs[facing=north,half=top,shape=outer_left]")
                void()
            void()
        void()

@rule()
def table_example():
    dining_table()
        

@rule(constraint=(Dimension.X >= 3))
def seat():
    with split(Dimension.Y, [1, -1]):
        with split(Dimension.Z, [-1, 1, 1]):
            void()
            void()
            with split(Dimension.X, [1, -1, 1]):
                with reorient(x=Dimension.Z):
                    fill("jungle_wall_sign[facing=west]")
                # fill("minecraft:spruce_log")
                fill("minecraft:oak_stairs[facing=south]")
                #fill("minecraft:spruce_log")
                fill("jungle_wall_sign[facing=east]")
        void()    
           
@rule(constraint=Constraint.ELSE)
def seat():
    with split(Dimension.Y, [1, -1]):
        with split(Dimension.Z, [1, 1, -1]):
                fill("minecraft:dark_oak_stairs[facing=north]")
                void()
                void()
        void()

@rule()
def stove():
    with split(Dimension.X, [-1, 1]):
        void()
        with split(Dimension.Z, [1, -1, 1]):
            void()
            with split(Dimension.Y, [-1, 1, -1]):
                fill("minecraft:smoker[facing=west]")
                fill("minecraft:campfire[lit=false,signal_fire=false]")
                void()
            void()

@rule()
def fridge():
    with split(Dimension.Z, [1, -1]):
        with split(Dimension.X, [1, -1, 1, 1, -1]):
            void()
            void()
            with split(Dimension.Y, [2, 1, -1]):
                fill("minecraft:barrel[facing=south]")
                fill("minecraft:snow[layers=1]")
                void()
            with split(Dimension.Y, [1, -1]):
                fill("minecraft:crafting_table")
                void()
            void()
        void()

@rule()
def bookshelf(): 

    BOOKSHELF_SIZE = random.randint(1, 3)

    with split(Dimension.Y, [BOOKSHELF_SIZE, 1, -1]):
        pieces_y = split(Dimension.Y, [1, 1], repeat=True)
        while (pieces_y):
            pieces_x = split(Dimension.X, [1, 1], repeat=True)
            while (pieces_x):
                fill("minecraft:bookshelf") if random.random() < 0.5 else fill("minecraft:chiseled_bookshelf[facing=south,slot_0_occupied=true,slot_1_occupied=true,slot_2_occupied=true,slot_3_occupied=true,slot_4_occupied=true,slot_5_occupied=true]")
                fill("minecraft:bookshelf") if random.random() < 0.5 else fill("minecraft:chiseled_bookshelf[facing=south,slot_0_occupied=true,slot_1_occupied=true,slot_2_occupied=true,slot_3_occupied=true,slot_4_occupied=true,slot_5_occupied=true]")
        fill("minecraft:oak_slab")
        void()

@rule()
def bookshelf_west(): 

    BOOKSHELF_SIZE = random.randint(1, 3)

    with split(Dimension.Y, [BOOKSHELF_SIZE, 1, -1]):
        pieces_y = split(Dimension.Y, [1, 1], repeat=True)
        while (pieces_y):
            pieces_x = split(Dimension.X, [1, 1], repeat=True)
            while (pieces_x):
                fill("minecraft:bookshelf") if random.random() < 0.5 else fill("minecraft:chiseled_bookshelf[facing=north,slot_0_occupied=true,slot_1_occupied=true,slot_2_occupied=true,slot_3_occupied=true,slot_4_occupied=true,slot_5_occupied=true]")
                fill("minecraft:bookshelf") if random.random() < 0.5 else fill("minecraft:chiseled_bookshelf[facing=north,slot_0_occupied=true,slot_1_occupied=true,slot_2_occupied=true,slot_3_occupied=true,slot_4_occupied=true,slot_5_occupied=true]")
        fill("minecraft:oak_slab")
        void()

@rule()
def library_seat():
    with split(Dimension.Y, [1, -1]):
        fill("minecraft:dark_oak_stairs[facing=south]")
        void()

@rule()
def library_table():
    with split(Dimension.Y, [1, -1]):
        with split(Dimension.X, [1, -1, 1]):
            fill("minecraft:oak_stairs[facing=west,half=top]")
            fill("minecraft:oak_slab[type=top]")
            fill("minecraft:oak_stairs[facing=east,half=top]")
        void()

@rule()
def hanging_lantern():
    with split(Dimension.Y, [-1, 1, 1]):
        void()
        fill("minecraft:lantern[hanging=true]")
        fill("minecraft:oak_fence")

@rule()
def short_plant():
    with split(Dimension.Y, [1, 1, 1, -1]):
        fill("minecraft:oak_planks")
        fill("minecraft:oak_fence")
        fill("minecraft:azalea_leaves")
        void()

@rule()
def tall_plant():
    with split(Dimension.Y, [1, 1, 2, -1]):
        fill("minecraft:oak_planks")
        fill("minecraft:oak_fence")
        fill("minecraft:azalea_leaves")
        void()

@rule()
def short_light():
    with split(Dimension.Y, [1, 1, 1, -1]):
        fill("minecraft:oak_planks")
        fill("minecraft:oak_fence")
        fill("minecraft:ochre_froglight")
        void()

@rule()
def tall_light():
    with split(Dimension.Y, [1, 1, 2, -1]):
        fill("minecraft:oak_planks")
        fill("minecraft:oak_fence")
        fill("minecraft:ochre_froglight")
        void()

@rule()
def bed():

    bed_colors = [
        "minecraft:white_bed[facing=east,part=foot]", 
        "minecraft:red_bed[facing=east,part=foot]",
        "minecraft:orange_bed[facing=east,part=foot]", 
        "minecraft:yellow_bed[facing=east,part=foot]",
        "minecraft:lime_bed[facing=east,part=foot]", 
        "minecraft:green_bed[facing=east,part=foot]",
        "minecraft:cyan_bed[facing=east,part=foot]", 
        "minecraft:light_blue_bed[facing=east,part=foot]",
        "minecraft:blue_bed[facing=east,part=foot]", 
        "minecraft:purple_bed[facing=east,part=foot]", 
        "minecraft:magenta_bed[facing=east,part=foot]", 
        "minecraft:pink_bed[facing=east,part=foot]"
    ]

    bed_foot = random.choice(bed_colors)

    bed_head = bed_foot.replace("part=foot", "part=head")

    with split(Dimension.Y, [1, -1]):
        with split(Dimension.X, [1, 1, -1]):
            fill(bed_foot)
            fill(bed_head)
            void()
        void()

@rule()
def crafting_table():
    with split(Dimension.Y, [1, -1]):
        fill("minecraft:crafting_table")
        void()

@rule()
def furnace():
    with split(Dimension.Y, [1, -1]):
        fill("minecraft:furnace[facing=north]") if random.random() < .5 else fill("minecraft:blast_furnace[facing=north]")
        void()

@rule()
def chest(): 
    with split(Dimension.Y, [1, -1]):
        fill("minecraft:chest[facing=north]")
        void()

@rule()
def carpet(): 

    carpet_colors = ["minecraft:white_carpet", 
                     "minecraft:red_carpet",
                     "minecraft:orange_carpet", 
                     "minecraft:yellow_carpet",
                     "minecraft:lime_carpet", 
                     "minecraft:green_carpet",
                     "minecraft:cyan_carpet", 
                     "minecraft:light_blue_carpet",
                     "minecraft:blue_carpet", 
                     "minecraft:purple_carpet", 
                     "minecraft:magenta_carpet", 
                     "minecraft:pink_carpet"
                    ]
    
    carpet_random_1 = random.choice(carpet_colors)
    carpet_random_2 = random.choice(carpet_colors)

    while carpet_random_2 == carpet_random_1:
        carpet_random_2 = random.choice(carpet_colors)

    carpet_patterns = [
        bordered_square_carpet, bordered_circle_carpet, checkered_carpet,
        cornered_carpet, stripped_x_carpet, stripped_z_carpet
    ]

    random.choice(carpet_patterns)(carpet_random_1, carpet_random_2)

@rule()
def bordered_square_carpet(carpet_color_1, carpet_color_2): 

    with split(Dimension.Y, [1, -1]):
        with split(Dimension.Z, [1, -1, 1]):
            fill(carpet_color_1)
            with split(Dimension.X, [1, -1, 1]):
                fill(carpet_color_1)
                fill(carpet_color_2)
                fill(carpet_color_1)
            fill(carpet_color_1)
        void()

@rule()
def bordered_circle_carpet(carpet_color_1, carpet_color_2): 

    with split(Dimension.Y, [1, -1]):
        with split(Dimension.Z, [1, -1, 1]):
            with split(Dimension.X, [1, -1, 1]):
                void()
                fill(carpet_color_2)
                void()
            with split(Dimension.X, [1, -1, 1]):
                fill(carpet_color_2)
                fill(carpet_color_1)
                fill(carpet_color_2)
            with split(Dimension.X, [1, -1, 1]):
                void()
                fill(carpet_color_2)
                void()
        void()

@rule()
def checkered_carpet(carpet_color_1, carpet_color_2): 

    with split(Dimension.Y, [1, -1]):
        pieces_x = split(Dimension.X, [1, 1], repeat=True)
        while pieces_x:
            pieces_z_1 = split(Dimension.Z, [1, 1], repeat=True)
            while pieces_z_1:
                fill(carpet_color_1)
                fill(carpet_color_2)
            pieces_z_2 = split(Dimension.Z, [1, 1], repeat=True)
            while pieces_z_2:
                fill(carpet_color_2)
                fill(carpet_color_1)
        void()

@rule()
def cornered_carpet(carpet_color_1, carpet_color_2): 

    with split(Dimension.Y, [1, -1]):
        with split(Dimension.Z, [1, -1, 1]):
            with split(Dimension.X, [1, -1, 1]):
                fill(carpet_color_1)
                fill(carpet_color_2)
                fill(carpet_color_1)
            with split(Dimension.X, [1, -1, 1]):
                fill(carpet_color_2)
                fill(carpet_color_1)
                fill(carpet_color_2)
            with split(Dimension.X, [1, -1, 1]):
                fill(carpet_color_1)
                fill(carpet_color_2)
                fill(carpet_color_1)
        void()

@rule()
def stripped_x_carpet(carpet_color_1, carpet_color_2): 

    with split(Dimension.Y, [1, -1]):
        pieces = split(Dimension.X, [1, 1], repeat=True)
        while pieces:
            fill(carpet_color_1)
            fill(carpet_color_2)
        void()

@rule()
def stripped_z_carpet(carpet_color_1, carpet_color_2): 

    with split(Dimension.Y, [1, -1]):
        pieces = split(Dimension.Z, [1, 1], repeat=True)
        while pieces:
            fill(carpet_color_1)
            fill(carpet_color_2)
        void()
         


# @rule(probability=1)
# def room():
#     #living room
#     with split(Dimension.X, [-1, 1]):
#         with split(Dimension.Z, [-1, 3]):
#             coffee_table()
#             seat()
#         side_table()

# @rule(probability=1)
# def room():
#     #dining room
#     with split(Dimension.Z, [1, -1]):
#         void()
#         with split(Dimension.X, [1, -1, 1]):
#             void()
#             with split(Dimension.Z, [1, -1, 1]):
#                 pieces = split(Dimension.X, [1, 1], repeat=True)
#                 while (pieces):
#                     seat()
#                     void()
#                 dining_table()
#                 void()
#             void()

# @rule(probability=1)
# def room():
#     #kitchen
#     with split(Dimension.Z, [-1, 1]):
#         with split(Dimension.X, [-1, 1]):
#             fridge()
#             stove()
#         dining_table()

# @rule(probability=1)
# def room():
#     #library
#     with split(Dimension.Y, [5, -1]):
#         with split(Dimension.X, [3, -1, 1]):
#             void()
#             with split(Dimension.Z, [1, -1]):
#                 bookshelf()
#                 pieces_z = split(Dimension.Z, [1, 1, 1], repeat=True)
#                 while (pieces_z):
#                     void()
#                     library_table()
#                     pieces_x = split(Dimension.X, [1, 1], repeat=True)
#                     while (pieces_x):
#                         void()
#                         library_seat() 
#             void()
#         with split(Dimension.Z, [1, -1]):    
#             void()      
#             pieces_z = split(Dimension.Z, [3, 1], repeat=True)
#             while (pieces_z):
#                 void()
#                 pieces_x = split(Dimension.X, [1, 1], repeat=True)
#                 while (pieces_x):
#                     void()
#                     hanging_lantern() 

@rule(probability=1)
def room():
    #bedroom 1
    with split(Dimension.Y, [1, -1, 1]):
        with split(Dimension.Z, [-1, 1]):
            with split(Dimension.X, [-1, 2]):
                with split(Dimension.Z, [1, -1, 1]):
                    void()
                    with split(Dimension.X, [2, -1, 1]):
                        void()
                        carpet()
                        void()
                    void()
                with split(Dimension.Z, [-1, 1, -1]):
                    void()
                    bed()
                    void()
            library_table()
        with split(Dimension.Z, [-1, 1]):
            void()
            with split(Dimension.X, [-1, 1, -1, 1, -1]):
                void()
                chest()
                void()
                furnace()
                void()
        with split(Dimension.Z, [-1, 1]):
            with split(Dimension.X, [-1, 1, -1]):
                void()
                with split(Dimension.Z, [-1, 1, -1]):
                    void()
                    hanging_lantern()
                    void()
                void()
            void()

@rule(probability=1)
def room():
    #bedroom 2
    with split(Dimension.Z, [1, 1, -1, 1, 1]):
        with split(Dimension.X, [-1, 2, -1, 2]):
            void()
            bookshelf()
            void()
            bookshelf()
        void()
        with split(Dimension.X, [2, -1, 1, 2]):
            void()
            carpet()
            void()
            with split(Dimension.Z, [-1, 2, -1]):
                void()
                bed() 
                void()
        void()
        with split(Dimension.X, [1, -1, 3, -1, 1]):
            tall_light()
            void()
            bookshelf_west()
            void()
            short_plant()

# @rule(probability=1)
# def room():
#     #living room 2
#     with split(Dimension.Y, [1, -1]):
#         with split(Dimension.Z, [-1, 2, -1]):
#             with split(Dimension.Z, [-1, 1, 1]):
#                     void()
#                     with split(Dimension.X, [-1, 2, -1]):
#                         void()
#                         fill("minecraft:dark_oak_stairs[facing=north]")
#                         void()
#                     void()
#             with split(Dimension.X, [-1, 2, -1]):
#                 with split(Dimension.X, [-1, 1, 1]):
#                     void()
#                     fill("minecraft:dark_oak_stairs[facing=west]")
#                     void()
#                 fill("minecraft:oak_planks")
#                 with split(Dimension.X, [1, 1, -1]):
#                     void()
#                     fill("minecraft:dark_oak_stairs[facing=east]")
#                     void()
#             with split(Dimension.Z, [-1, 1, 1]):
#                     void()
#                     with split(Dimension.X, [-1, 2, -1]):
#                         void()
#                         fill("minecraft:dark_oak_stairs[facing=south]")
#                         void()
#                     void()
#         void()

def performOperation(world, dim, selection_group, options):
    box = selection_group.selection_boxes[0]
    # Initialize the grammar system
    sc = start_symbol(BoundingBox(box.min, box.shape), world, dim)
    if sc is not None:
        room() # This calls your main rule!

# This dictionary tells Amulet the name to display in the operations list
export = {
    "name": "Make House Interior", # This name will appear in the Amulet UI
    "operation": performOperation,
}