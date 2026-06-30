import random
import math
from amulet.api.selection import SelectionGroup
from amulet.api.block     import Block
from GrammarBox           import BoundingBox
from MCSplitGrammar       import (
    rule, split, void, fill,
    start_symbol, Dimension, clearrules,
)
from SplitGrammar import skip
from SettlementRegistry import STRUCTURE_REGISTRY

clearrules(__file__)

MAX_PLACEMENT_ATTEMPTS = 200
LAYOUT_SEED = 42
MIN_REGION_X = 30
MIN_REGION_Z = 30

GROUND_PALETTE = [
    ("minecraft:stone",          40),
    ("minecraft:cobblestone",    20),
    ("minecraft:andesite",       15),
    ("minecraft:diorite",        10),
    ("minecraft:gravel",         10),
    ("minecraft:granite",         5),
]

UNDERGROUND_PALETTE = [
    ("minecraft:stone",    60),
    ("minecraft:andesite", 15),
    ("minecraft:diorite",  10),
    ("minecraft:granite",  10),
    ("minecraft:gravel",    5),
]

_placements     = []
_sub_placements = []
_region_w       = 0
_region_d       = 0
_surface_y      = 0
_sub_depth      = 0


def _weighted_block(palette, rng):
    blocks  = [Block.from_string_blockstate(bs) for bs, _ in palette]
    weights = [w for _, w in palette]
    total   = sum(weights)
    r       = rng.random() * total
    acc     = 0
    for blk, w in zip(blocks, weights):
        acc += w
        if r <= acc:
            return blk
    return blocks[0]


def _fill_underground(world, dimension, sel, platform_version):
    rng     = random.Random(LAYOUT_SEED + 2)
    y_start = sel.min[1]
    y_end   = sel.min[1] + _sub_depth
    for x in range(sel.min[0], sel.max[0]):
        for z in range(sel.min[2], sel.max[2]):
            for y in range(y_start, y_end):
                world.set_version_block(
                    x, y, z, dimension, platform_version,
                    _weighted_block(UNDERGROUND_PALETTE, rng))


def _paint_surface_floor(world, dimension, sel, platform_version):
    rng       = random.Random(LAYOUT_SEED + 1)
    surface_y = sel.min[1] + _sub_depth
    for x in range(sel.min[0], sel.max[0]):
        for z in range(sel.min[2], sel.max[2]):
            world.set_version_block(
                x, surface_y, z, dimension, platform_version,
                _weighted_block(GROUND_PALETTE, rng))
                
def _clear_air(world, dimension, sel, platform_version):
    rng       = random.Random(LAYOUT_SEED + 1)
    surface_y = sel.min[1] + _sub_depth
    for x in range(sel.min[0], sel.max[0]):
        for y in range(surface_y+1, sel.max[1]+10):
            for z in range(sel.min[2], sel.max[2]):
                world.set_version_block(
                    x, y, z, dimension, platform_version, Block.from_string_blockstate("minecraft:air"))


def _boxes_overlap(ax, az, aw, ad, gap_a, bx, bz, bw, bd, gap_b):
    margin = max(gap_a, gap_b)
    return not (
        ax + aw + margin <= bx or
        bx + bw + margin <= ax or
        az + ad + margin <= bz or
        bz + bd + margin <= az
    )


def _plan_layout(entries, region_w, region_d):
    n = len(entries)
    if n == 0:
        return []

    cols    = math.ceil(math.sqrt(n))
    rows    = math.ceil(n / cols)
    cell_w  = region_w // cols
    cell_d  = region_d // rows

    placements   = []
    placed_rects = []

    for i, entry in enumerate(entries):
        fw  = entry["footprint_x"]
        fd  = entry["footprint_z"]
        gap = entry.get("gap", 2)

        col     = i % cols
        row     = i // cols
        cell_ox = col * cell_w
        cell_oz = row * cell_d

        placed = False

        cx_min = cell_ox
        cx_max = min(cell_ox + cell_w - fw, region_w - fw)
        cz_min = cell_oz
        cz_max = min(cell_oz + cell_d - fd, region_d - fd)

        if cx_max >= cx_min and cz_max >= cz_min:
            for _ in range(MAX_PLACEMENT_ATTEMPTS):
                cx = random.randint(cx_min, cx_max)
                cz = random.randint(cz_min, cz_max)
                if not any(_boxes_overlap(cx, cz, fw, fd, gap, px, pz, pw, pd, pg)
                           for (px, pz, pw, pd, pg) in placed_rects):
                    placed_rects.append((cx, cz, fw, fd, gap))
                    placements.append((entry, cx, cz))
                    placed = True
                    break

        if not placed:
            for _ in range(MAX_PLACEMENT_ATTEMPTS):
                cx = random.randint(0, max(0, region_w - fw))
                cz = random.randint(0, max(0, region_d - fd))
                if not any(_boxes_overlap(cx, cz, fw, fd, gap, px, pz, pw, pd, pg)
                           for (px, pz, pw, pd, pg) in placed_rects):
                    placed_rects.append((cx, cz, fw, fd, gap))
                    placements.append((entry, cx, cz))
                    placed = True
                    break

        if not placed:
            print(f"  [FAIL] Could not place '{entry['name']}'.")

    return placements


@rule
def settlement_root():
    if _sub_depth > 0:
        with split(Dimension.Y, [_sub_depth, _surface_y]):
            _place_all_underground()
            _place_all_surface()
    else:
        _place_all_surface()


@rule
def _place_all_surface():
    skip()


@rule
def _place_all_underground():
    skip()


def _place_structures_direct(world, dimension, sel, platform_version):
    surface_y_abs = sel.min[1] + _sub_depth

    for entry, lx, lz in _placements:
        fw = entry["footprint_x"]
        fd = entry["footprint_z"]
        fh = entry["height"]

        abs_origin = (sel.min[0] + lx, surface_y_abs, sel.min[2] + lz)
        box = BoundingBox(abs_origin, (fw, fh, fd))

        print(f"  Building '{entry['name']}' at {abs_origin} size ({fw},{fh},{fd})")

        from MCSplitGrammar import start_symbol as mc_start
        sc = mc_start(box, world, dimension)
        if sc is not None:
            entry["builder_rule"]()

    for entry, lx, lz in _sub_placements:
        sub_fw = entry.get("sub_footprint_x", entry["footprint_x"])
        sub_fd = entry.get("sub_footprint_z", entry["footprint_z"])
        sub_fh = entry.get("sub_height", 10)
        ox = lx + entry.get("sub_offset_x", (entry["footprint_x"] - sub_fw) // 2)
        oz = lz + entry.get("sub_offset_z", (entry["footprint_z"] - sub_fd) // 2)

        abs_origin = (sel.min[0] + ox, surface_y_abs - sub_fh, sel.min[2] + oz)
        box = BoundingBox(abs_origin, (sub_fw, sub_fh, sub_fd))

        print(f"  Building sub '{entry['name']} shaft' at {abs_origin} size ({sub_fw},{sub_fh},{sub_fd})")

        from MCSplitGrammar import start_symbol as mc_start
        sc = mc_start(box, world, dimension)
        if sc is not None:
            entry["sub_builder_rule"]()


def performOperation(world, dimension, selection_group: SelectionGroup, options: dict):
    global _placements, _sub_placements, _region_w, _region_d, _surface_y, _sub_depth

    if len(selection_group.selection_boxes) != 1:
        print("Please select exactly one box.")
        return

    sel   = selection_group.selection_boxes[0]
    reg_w = sel.max[0] - sel.min[0]
    reg_y = sel.max[1] - sel.min[1]
    reg_d = sel.max[2] - sel.min[2]

    max_surface_h = max(e["height"]            for e in STRUCTURE_REGISTRY)
    max_sub_h     = max(e.get("sub_height", 0) for e in STRUCTURE_REGISTRY)
    required_y    = max_surface_h + max_sub_h

    if reg_w < MIN_REGION_X or reg_d < MIN_REGION_Z:
        print(f"Selection too small. Need at least {MIN_REGION_X}x?x{MIN_REGION_Z} (XxZ).")
        return
    if reg_y < required_y:
        print(f"Selection too shallow. Need Y >= {required_y} "
              f"(surface={max_surface_h} + underground={max_sub_h}). "
              f"Your selection is Y={reg_y}.")
        return

    platform_version = (world.level_wrapper.platform, world.level_wrapper.version)

    _surface_y = max_surface_h
    _sub_depth = max_sub_h
    _region_w  = reg_w
    _region_d  = reg_d

    print(f"Settlement: {reg_w}x{reg_y}x{reg_d}  origin={tuple(sel.min)}")
    print(f"Underground: Y+0..{_sub_depth} | Surface: Y+{_sub_depth}..{_sub_depth+_surface_y}")

    print("Filling underground stone mass...")
    _fill_underground(world, dimension, sel, platform_version)

    print("Painting surface floor...")
    _paint_surface_floor(world, dimension, sel, platform_version)
    _clear_air(world, dimension, sel, platform_version)

    random.seed(LAYOUT_SEED)
    to_place = []
    for entry in STRUCTURE_REGISTRY:
        for _ in range(entry.get("count", 1)):
            to_place.append(entry)
    random.shuffle(to_place)

    placements = _plan_layout(to_place, reg_w, reg_d)
    print(f"Planned {len(placements)}/{len(to_place)} placements:")
    for entry, lx, lz in placements:
        print(f"  '{entry['name']}' at local XZ ({lx}, {lz})")

    _placements     = placements
    _sub_placements = [(e, lx, lz) for (e, lx, lz) in placements
                       if e.get("has_substructure") and e.get("sub_builder_rule")]

    print("Placing structures...")
    _place_structures_direct(world, dimension, sel, platform_version)

    print("Settlement complete.")


export = {
    "name": "Gen: Mining Settlement",
    "operation": performOperation,
}