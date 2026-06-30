from SplitGrammar import rule, split, reorient, void, fill, skip, Dimension, Direction, Constraint, Scope, clearrules, orientation, BlockType
import SplitGrammar
import random

from amulet.api.block import Block
from amulet.api.selection import SelectionGroup
from amulet.api.level import BaseLevel


class Gradient:
    """
    Describes a gradient fill across a bounding box.

    Usage:
        fill(Gradient("deepslate", "tuff", "andesite", method="linear", direction="y"))

    With N materials the 0-1 range is divided into 2N-1 equal zones:
        pure(0), mix(0-1), pure(1), mix(1-2), ..., pure(N-1)

    Methods:
        "linear"  - transition zones blend neighbours with linearly interpolated probability
        "normal"  - no mixing; each of N equal zones is one pure material
        "bezier"  - Bernstein polynomial weighting; middle materials peak in the centre and are always mixed
    """

    def __init__(self, *materials, method="linear", direction="y"):
        if len(materials) < 2 and method != "normal":
            raise ValueError("Gradient requires at least 2 materials for the '{}' method".format(method))
        if len(materials) < 1:
            raise ValueError("Gradient requires at least 1 material")
        if direction not in ("x", "y", "z"):
            raise ValueError("direction must be 'x', 'y', or 'z'")
        if method not in ("linear", "normal", "bezier"):
            raise ValueError("method must be 'linear', 'normal', or 'bezier'")

        # Resolve every material to a Block object
        resolved = []
        for m in materials:
            if isinstance(m, str):
                if ":" not in m:
                    m = "minecraft:" + m
                resolved.append(Block.from_string_blockstate(m))
            elif isinstance(m, Block):
                resolved.append(m)
            else:
                resolved.append(m)  # allow pre-registered int ids to pass through
        self.materials = resolved
        self.method = method
        self.direction = direction

    #  Core API – called once per block position
    def get_block_at(self, t):
        """Return the Block to place at normalised position *t* (0-1)."""
        t = max(0.0, min(1.0, t))  # clamp

        if self.method == "normal":
            return self._normal(t)
        elif self.method == "linear":
            return self._linear(t)
        elif self.method == "bezier":
            return self._bezier(t)
        return self.materials[0]

   
    #  Method: normal  (no mixing)
    def _normal(self, t):
        n = len(self.materials)
        idx = int(t * n)
        if idx >= n:
            idx = n - 1
        return self.materials[idx]


    #  Method: linear  (transition zones blend neighbours)
    def _linear(self, t):
        n = len(self.materials)
        num_zones = 2 * n - 1          # pure + mix zones
        zone_width = 1.0 / num_zones

        zone_index = int(t / zone_width)
        if zone_index >= num_zones:
            zone_index = num_zones - 1

        if zone_index % 2 == 0:
            # Pure zone – material index = zone_index // 2
            return self.materials[zone_index // 2]
        else:
            # Mix (transition) zone between two neighbours
            mat_a_idx = zone_index // 2
            mat_b_idx = mat_a_idx + 1

            zone_start = zone_index * zone_width
            # How far through this transition zone (0-1)
            blend = (t - zone_start) / zone_width

            # blend=0 -> 100 % A,  blend=1 -> 100 % B
            weight_b = blend
            weight_a = 1.0 - blend

            return random.choices(
                [self.materials[mat_a_idx], self.materials[mat_b_idx]],
                [weight_a, weight_b]
            )[0]


    #  Method: bezier  (Bernstein basis polynomial weighting)
    def _bezier(self, t):
        """Use Bernstein basis polynomials as probability weights.

        Each material i gets weight C(n,i) · t^i · (1-t)^(n-i) where
        n = len(materials)-1.  Only the first and last materials reach
        100% (at the edges); middle materials peak in the centre and are
        always mixed with their neighbours.
        """
        n = len(self.materials)
        degree = n - 1
        weights = []
        for i in range(n):
            # Binomial coefficient C(degree, i)
            coeff = 1
            for j in range(i):
                coeff = coeff * (degree - j) // (j + 1)
            w = coeff * (t ** i) * ((1.0 - t) ** (degree - i))
            weights.append(w)
        return random.choices(self.materials, weights)[0]



class MCScope(Scope):
    def __init__(self, level, box, dimension, **kwargs):
        super(MCScope, self).__init__(box, **kwargs)
        self.level = level
        self.dimension = dimension
        self.platform_version = (level.level_wrapper.platform, level.level_wrapper.version)

    def make_child(self, box, **kwargs):
        return MCScope(self.level, box, self.dimension, **kwargs)
        
    def set_material(self, material):
        # ---- Gradient fill ----
        if isinstance(material, Gradient):
            direction = material.direction
            if direction == "x":
                lo, hi = self.box.minx, self.box.maxx
            elif direction == "y":
                lo, hi = self.box.miny, self.box.maxy
            else:  # "z"
                lo, hi = self.box.minz, self.box.maxz
            span = hi - lo

            for (x, y, z) in self.box.positions:
                if span <= 1:
                    t = 0.5  # single-block edge case → middle material
                else:
                    coord = x if direction == "x" else (y if direction == "y" else z)
                    t = (coord - lo) / (span - 1)  # 0-1 inclusive on both ends

                mat = material.get_block_at(t)
                if isinstance(mat, str):
                    mat = Block.from_string_blockstate(mat)
                self.level.set_version_block(x, y, z, self.dimension, self.platform_version, mat)
            return

        # ---- Dict (weighted random) or single material ----
        mat = material
        for (x,y,z) in self.box.positions:
            if isinstance(material, dict):
                mat = random.choices(list(material.keys()), list(material.values()))[0]
            if isinstance(mat, str):
                mat = Block.from_string_blockstate(mat)
            self.level.set_version_block(x, y, z, self.dimension, self.platform_version, mat) # set block
            
    def get_blocks(self):
        to_return = {}
        for (x, y, z) in self.box.positions:
            # From https://minecraft.fandom.com/wiki/Solid_block
            if self.level.blockAt(x, y, z) not in [
                block.ID
                for block in [
                    alphaMaterials.Air,
                    alphaMaterials.Web,
                    alphaMaterials.Sapling,
                ]
            ]:
                to_return[(x, y, z)] = BlockType.SOLID
            else:
                to_return[(x, y, z)] = BlockType.NONSOLID
        return to_return


def start_symbol(box: SelectionGroup, level: "BaseLevel", dimension):
    scope = MCScope(level=level, box=box, dimension=dimension, source="Root")
    return SplitGrammar.start_symbol(scope)

    
SplitGrammar.register_material(-1 ,Block.from_string_blockstate("minecraft:stone"))
SplitGrammar.register_material(0, Block.from_string_blockstate("minecraft:air"))
SplitGrammar.register_material(1, Block.from_string_blockstate("minecraft:cobblestone"))
SplitGrammar.register_material(2, Block.from_string_blockstate("minecraft:dirt"))
SplitGrammar.register_material(3, Block.from_string_blockstate("minecraft:granite"))
SplitGrammar.register_material(4, Block.from_string_blockstate("minecraft:diorite"))
SplitGrammar.register_material(5, Block.from_string_blockstate("minecraft:andesite"))
SplitGrammar.register_material(6, Block.from_string_blockstate("minecraft:quartz_block"))
SplitGrammar.register_material(7, Block.from_string_blockstate("minecraft:oak_stairs"))
SplitGrammar.register_material(8, Block.from_string_blockstate("minecraft:oak_stairs[facing=east]"))
SplitGrammar.register_material(9, Block.from_string_blockstate("minecraft:oak_stairs[facing=west]"))
SplitGrammar.register_material(10, Block.from_string_blockstate("minecraft:oak_stairs[facing=north]"))
SplitGrammar.register_material(11, Block.from_string_blockstate("minecraft:oak_stairs[facing=south]"))
SplitGrammar.register_material(12, Block.from_string_blockstate("minecraft:glass"))
SplitGrammar.register_material(13, Block.from_string_blockstate("minecraft:oak_door[half=upper,facing=north]"))
SplitGrammar.register_material(14, Block.from_string_blockstate("minecraft:oak_door[half=lower,facing=north]"))
SplitGrammar.register_material(15, Block.from_string_blockstate("minecraft:oak_door[half=upper,facing=west]"))
SplitGrammar.register_material(16, Block.from_string_blockstate("minecraft:oak_door[half=lower,facing=west]"))
SplitGrammar.register_material(17, Block.from_string_blockstate("minecraft:oak_slab"))
SplitGrammar.register_material(18, Block.from_string_blockstate("minecraft:oak_slab[type=top]"))
SplitGrammar.register_material(19, Block.from_string_blockstate("minecraft:oak_stairs[facing=east,half=top]"))
SplitGrammar.register_material(20, Block.from_string_blockstate("minecraft:oak_stairs[facing=west,half=top]"))
SplitGrammar.register_material(21, Block.from_string_blockstate("minecraft:oak_stairs[facing=north,half=top]"))
SplitGrammar.register_material(22, Block.from_string_blockstate("minecraft:oak_stairs[facing=south,half=top]"))
SplitGrammar.register_material(23, Block.from_string_blockstate("minecraft:oak_log"))
SplitGrammar.register_material(24, Block.from_string_blockstate("minecraft:oak_planks"))
SplitGrammar.register_material(25, Block.from_string_blockstate("minecraft:stone_bricks"))
SplitGrammar.register_material(26, Block.from_string_blockstate("minecraft:mossy_stone_bricks"))
SplitGrammar.register_material(27, Block.from_string_blockstate("minecraft:cracked_stone_bricks"))
SplitGrammar.register_material(28, Block.from_string_blockstate("minecraft:spruce_planks"))
SplitGrammar.register_material(29, Block.from_string_blockstate("minecraft:spruce_stairs[facing=east]"))
SplitGrammar.register_material(30, Block.from_string_blockstate("minecraft:spruce_stairs[facing=west]"))
SplitGrammar.register_material(31, Block.from_string_blockstate("minecraft:spruce_stairs[facing=north]"))
SplitGrammar.register_material(32, Block.from_string_blockstate("minecraft:spruce_stairs[facing=south]"))
SplitGrammar.register_material(33, Block.from_string_blockstate("minecraft:spruce_stairs[facing=east,half=top]"))
SplitGrammar.register_material(34, Block.from_string_blockstate("minecraft:spruce_stairs[facing=west,half=top]"))
SplitGrammar.register_material(35, Block.from_string_blockstate("minecraft:spruce_stairs[facing=north,half=top]"))
SplitGrammar.register_material(36, Block.from_string_blockstate("minecraft:spruce_stairs[facing=south,half=top]"))
SplitGrammar.register_material(37, Block.from_string_blockstate("minecraft:spruce_slab"))
SplitGrammar.register_material(38, Block.from_string_blockstate("minecraft:spruce_slab[type=top]"))
SplitGrammar.register_material(39, Block.from_string_blockstate("minecraft:oak_fence[east=true,west=true]"))
SplitGrammar.register_material(40, Block.from_string_blockstate("minecraft:oak_fence[north=true,south=true]"))