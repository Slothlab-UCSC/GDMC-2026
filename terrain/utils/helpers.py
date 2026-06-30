from __future__ import annotations
from typing import Iterable, Tuple, Callable, Optional
from amulet.api.block import Block
from amulet.api.errors import ChunkDoesNotExist

__all__ = [
    # constants
    "AIR_NAMES",
    "PLANT_KEYWORDS",
    "TREE_STRUCTURAL_KEYWORDS",
    "LEAF_KEYWORDS",
    "HEIGHTMAP_IGNORE_KEYWORDS",
    "TREE_DETECTION_KEYWORDS",
    # helpers
    "is_air",
    "is_leaf",
    "is_tree",
    "is_water",
    "is_lava",
    "is_heightmap_ignorable",
    "base_name",
    "name_tokens",
    "has_any_token",
    # world access
    "get_block",
    "set_block",
    "check_block",
]

AIR_NAMES: Tuple[str, ...] = ("air", "cave_air", "void_air", "bubble_column")

PLANT_KEYWORDS: Tuple[str, ...] = (
    # Saplings & young trees
    "sapling", "azalea",
    # Flowers
    "dandelion", "poppy", "blue_orchid", "allium", "azure_bluet", "tulip",
    "oxeye_daisy", "cornflower", "lily_of_the_valley", "sunflower", "lilac",
    "rose_bush", "peony", "wither_rose", "wildflowers",
    # Grasses & ferns
    "tall_grass", "grass", "large_fern", "short_grass", "fern", "plant", "double_plant",
    # Vines & groundcovers
    "vine", "vines", "moss", "lichen",
    # Mushrooms
    "brown_mushroom", "red_mushroom", "mushroom",
    # Lush-cave flora
    "dripleaf", "spore_blossom",
    # Aquatic plants
    "kelp", "seagrass", "kelp_plant", "sea_pickle", "lily_pad", "coral", "fan",
    # Crops & bushes
    "wheat", "carrot", "potato", "beetroot", "pumpkin", "melon", "stem",
    "sugar_cane", "cactus", "bamboo", "cocoa", "sweet_berry_bush",
    # Misc
    "leaf_litter", "roots", "dead_bush",
)

TREE_STRUCTURAL_KEYWORDS: Tuple[str, ...] = ("log", "wood")
LEAF_KEYWORDS: Tuple[str, ...] = ("leaves",)

HEIGHTMAP_IGNORE_KEYWORDS: Tuple[str, ...] = (
    PLANT_KEYWORDS + TREE_STRUCTURAL_KEYWORDS + LEAF_KEYWORDS
)

TREE_DETECTION_KEYWORDS: Tuple[str, ...] = TREE_STRUCTURAL_KEYWORDS

def base_name(blk: Block) -> str:
    """Safe access to a block's base_name ('' if missing)."""
    return getattr(blk, "base_name", "") or ""

def name_tokens(name: str) -> Tuple[str, ...]:
    """Split a block base_name into '_' tokens."""
    return tuple((name or "").split("_"))

def has_any_token(name: str, tokens: Iterable[str]) -> bool:
    """True if any token in `tokens` appears in `name` (token-level)."""
    nt = name_tokens(name)
    return any(t in nt for t in tokens)

def is_air(blk: Block) -> bool:
    """True if the block is any kind of air or bubble column."""
    return base_name(blk) in AIR_NAMES

def is_leaf(blk: Block) -> bool:
    """True if block name tokens indicate leaves."""
    bn = base_name(blk)
    return ("leaves" in name_tokens(bn)) or bn.endswith("_leaves")

def is_tree(blk: Block) -> bool:
    """True if the block is a structural tree element (log/wood)."""
    bn = base_name(blk)
    nt = name_tokens(bn)
    return ("log" in nt or bn.endswith("_log") or "wood" in nt or bn.endswith("_wood"))

def is_water(blk: Block) -> bool:
    """True if block represents any water variant."""
    bn = base_name(blk)
    return ("water" in name_tokens(bn)) or ("water" in bn)

def is_lava(blk: Block) -> bool:
    """True if block represents any lava variant."""
    bn = base_name(blk)
    return ("lava" in name_tokens(bn)) or ("lava" in bn)

def is_heightmap_ignorable(blk: Block) -> bool:
    """True if block should be skipped for heightmap (foliage, logs, leaves, etc.)."""
    bn = base_name(blk)
    nt = name_tokens(bn)
    return any(t in nt for t in HEIGHTMAP_IGNORE_KEYWORDS) or any(
        k in bn for k in HEIGHTMAP_IGNORE_KEYWORDS
    )

def get_block(world, x: int, y: int, z: int, dim: str, game_version) -> Optional[Block]:
    """
    Safely get a Block from the world.
    """
    try:
        blk, _ = world.get_version_block(x, y, z, dim, game_version)
        return blk
    except ChunkDoesNotExist:
        return None

def set_block(world, x: int, y: int, z: int, dim: str, blk: Block, game_version) -> None:
    """Safely set a Block in the world."""
    world.set_version_block(x, y, z, dim, game_version, blk)

def check_block(
    world,
    x: int,
    y: int,
    z: int,
    dim: str,
    game_version,
    predicate: Callable[[Block], bool],
) -> bool:
    """
    Return True if a block exists at (x,y,z) and `predicate(block)` is True.
    """
    blk = get_block(world, x, y, z, dim, game_version)
    return blk is not None and predicate(blk)
